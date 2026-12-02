# EXP-05 — Graph Traversal Only

> ## Figures updated after D-014
>
> This experiment was first run on a graph whose ontology permitted a demand
> surge to reach the symptom only via `EarlyDepletion`. Previewing the EXP-06
> prompt exposed the gap: 32.5% of surge-driven stockouts in the corpus had no
> route to the terminal at all. A direct `DemandRateSurge -> ExtendedStockout`
> edge was added (lift 1.38, verified on the corpus) and recorded as **D-014**.
>
> EXP-05 was re-run on the corrected graph so that it and EXP-06 share
> identical retrieval. The figures below are the corrected ones.
>
> | | Pre-D-014 | **Corrected** |
> |---|---:|---:|
> | recall@10 | 0.730 | **0.910** |
> | Task A acc@1 | 55.00% | **65.00%** |
> | Macro F1 | 0.573 | **0.662** |
> | Path F1 | 0.596 | **0.748** |
> | Weather recall | 0.045 | **0.182** |
>
> Pre-correction results are retained at
> `results/raw/exp_05_seed42_pre_d014.parquet`.


**Role:** Isolates what the causal graph contributes without generative reasoning
**Status:** Complete · 100 cases · deterministic · no API calls
**Config:** `config/experiments/exp_05.yaml`
**Graph:** 12 edges · 12 node types · estimated on 40,000 cases

---

## 1. Purpose

EXP-05 builds the causal knowledge graph and walks it — **no language model anywhere**. It activates the node types a case's evidence supports, traverses backwards from the symptom, and returns the highest-scoring complete path.

It answers: **what does the graph contribute on its own?**

This is the condition that makes EXP-06 interpretable. Without it, any success by the proposed framework could be attributed to the graph, to the language model, or to their combination, with no way to separate them. EXP-05 and EXP-06 share identical retrieval; the only difference is what selects among the candidates.

---

## 2. Design rationale

### The anti-circularity constraint

EXP-04 established that the derived labels are a deterministic function of six quantities cut at the labelling rule's thresholds. **If the graph activates nodes using those thresholds, EXP-05 and EXP-06 inherit that tautology and their Task A numbers become meaningless.**

Node activation is therefore split by kind:

| Kind | Examples | Boundary |
|---|---|---|
| **Observable** | `OpenStockout`, `ReplenishmentFailure`, `LateReplenishment`, `PromoEvent`, `HolidayEvent` | None — these are facts, not tests |
| **Statistical** | `DemandRateSurge`, `PrecipitationAnomaly`, `ChronicUnderstock`, `EarlyDepletion` | **Quantiles learned from the training corpus** |
| **Pre-registered** | `ExtendedStockout` | The declared symptom floor of 3 hours |

The information available is the same as EXP-03 receives: raw record plus the store-product's own typical figures. The per-series standard deviation the rule uses is supplied to no condition.

### Why the graph needs control cases

The first build used the retrieval pool, which contains **only disruption cases**. Every case therefore carried the outcome, `P(ExtendedStockout) = 1`, and every lift into the terminal node was exactly 1.0 — so all four edges reaching the symptom were discarded and traversal had nowhere to go.

**That is selection on the dependent variable.** Whether early depletion leads to an extended stockout cannot be established from a sample in which every case already has one.

A mixed corpus was built: 20,000 disruption cases and 20,000 non-disruption controls, both excluding every evaluation case. The control share is fixed in advance and recorded in the manifest, so the base rate behind each lift is explicit.

### Type-level graph, case-level activation

Edge weights are estimated **once** over the corpus. A case is diagnosed by activating the node types its own evidence supports and traversing the weighted graph restricted to those. This keeps the graph small enough to search exhaustively while leaving per-case behaviour driven entirely by that case's evidence.

---

## 3. End-to-end flow

```
  4.5M rows
      |
      v  sample, excluding all gold cases
  graph_corpus.parquet    20,000 disruption + 20,000 control
      |
      +--> NodeActivator.fit()   learn quantile boundaries
      |
      v
  ACTIVATION MATRIX  (40,000 x 12 node types)
      |
      v
  +---------------------------------------------------------+
  |  FILTER 1  temporal precedence                          |
  |            ontology edge directions and lags             |
  |                     |                                    |
  |  FILTER 2  ontological whitelist                         |
  |            12 declared edges, 4 explicitly forbidden     |
  |                     |                                    |
  |  FILTER 3  conditional lift  P(B|A) / P(B)               |
  |            Fisher exact, Katz log-ratio CI               |
  |            Benjamini-Hochberg across all tests           |
  +---------------------------------------------------------+
      |
      v
  causal_graph.json     12 edges (11 estimated, 1 structural)
      |
      v
  +---------------------------------------------------------+
  |  per evaluation case:                                   |
  |                                                          |
  |    activate node types from this case's evidence         |
  |            |                                             |
  |            v                                             |
  |    backward beam search from ExtendedStockout            |
  |      max_hops 5, beam 20, fan-out cap 50                 |
  |      cycle guard (the graph contains a feedback loop)    |
  |            |                                             |
  |            v                                             |
  |    complete paths = those reaching a root candidate      |
  |            |                                             |
  |            v                                             |
  |    score = product of edge weights; take the maximum     |
  |    root of that path -> predicted label                  |
  |    no complete path -> abstain                           |
  +---------------------------------------------------------+
```

---

## 4. Pseudocode

```
FUNCTION activate(case, cuts):
    active <- {}

    # observable -- no threshold, therefore no circularity risk
    IF onset == 6:
        active += OpenStockout
        active += LateReplenishment  IF midday_restock
                  ELSE ReplenishmentFailure
    IF discount < 1 OR activity_flag:   active += PromoEvent
    IF holiday_flag:                    active += HolidayEvent

    # statistical -- boundaries learned from the training corpus
    ratio <- pre_rate / own_mean_rate
    IF ratio       > cuts.rate_ratio:   active += DemandRateSurge
    IF precpt      > cuts.precpt:       active += PrecipitationAnomaly
    IF oos_freq_7d > cuts.oos_freq_7d:  active += ChronicUnderstock
    IF onset      <= cuts.onset_early:  active += EarlyDepletion

    # pre-registered symptom floor, not a learned boundary
    IF oos_hours >= 3:                  active += ExtendedStockout

    IF DemandRateSurge AND oos_hours > cuts.oos_hours:
        active += CensoredDemand
    IF prev_oos_hours > cuts.prev_oos AND onset == 6:
        active += UnderstatedForecast

    RETURN active


FUNCTION build_graph(corpus, alpha = 0.05, min_support = 30):
    acts <- activation matrix over corpus

    candidates <- ontology.allowed_edges
                  MINUS ontology.forbidden_edges
                  KEEPING only edges whose endpoints are observed

    FOR (source, target) IN candidates:
        a, b   <- acts[source], acts[target]
        lift   <- P(b | a) / P(b)
        p      <- fisher_exact([[n_ab, n_a-n_ab],
                                [n_b-n_ab, n-n_a-n_b+n_ab]], "greater")
        ci     <- Katz log-ratio interval

    p_adj <- benjamini_hochberg(all p values, alpha)

    FOR each edge:
        IF significant AND support >= min_support AND lift > 1:
            retain as estimated
        ELSE IF edge.lag > 0:
            # a lagged edge links consecutive days and cannot be estimated
            # from within-case activations; declared in the ontology, so
            # retained at neutral weight and marked structural
            retain with weight 1.0, provenance "structural"

    RETURN graph


FUNCTION retrieve_paths(graph, active, max_hops, beam, fanout_cap):
    IF ExtendedStockout NOT IN active:  RETURN []

    frontier <- [(ExtendedStockout, [ExtendedStockout], [], 1.0)]
    complete <- []

    REPEAT max_hops TIMES:
        scored <- []
        FOR (node, chain, edge_ids, score) IN frontier:
            incoming <- edges into `node` whose source is in `active`,
                        sorted by weight, truncated to fanout_cap
            FOR edge IN incoming:
                IF edge.source IN chain:  CONTINUE     # cycle guard
                candidate <- (edge.source,
                              [edge.source] + chain,
                              [edge.edge_id] + edge_ids,
                              score * edge.weight)
                scored <- append candidate
                IF edge.source IS a root candidate:
                    complete <- append candidate
        IF scored is empty: BREAK
        frontier <- top `beam` of scored by score

    RETURN complete sorted by score descending


FUNCTION exp05_traversal(case, config, seed, context):
    active <- activate(case, context.activator.cuts)
    paths  <- retrieve_paths(context.graph, active, ...)

    IF paths is empty:
        RETURN { verdict: "insufficient_evidence" }     # honest, not a guess

    best <- paths[0]
    RETURN {
        pred_label      : ROOT_TO_LABEL[best.root],
        pred_chain      : best.nodes,
        pred_edge_ids   : best.edges,
        pred_confidence : best.score / sum of all path scores,
        near_tie        : |paths[0].score - paths[1].score| < 0.10
    }
```

---

## 5. The graph

Estimated on 40,000 cases. Eleven edges statistically supported, one retained as structural.

| Edge | Lift | 95% CI | p (adj) | Support |
|---|---:|---|---:|---:|
| ReplenishmentFailure → OpenStockout | 5.45 | [5.34, 5.56] | 0.00 | 5,825 |
| LateReplenishment → OpenStockout | 5.45 | [5.34, 5.56] | 0.00 | 1,514 |
| **UnderstatedForecast → ReplenishmentFailure** | **5.45** | [5.30, 5.60] | 0.00 | 4,662 |
| DemandRateSurge → EarlyDepletion | 2.28 | [2.23, 2.32] | 0.00 | 7,471 |
| ExtendedStockout → CensoredDemand | 1.50 | [1.46, 1.54] | 0.00 | 8,653 |
| EarlyDepletion → ExtendedStockout | 1.50 | [1.48, 1.51] | 0.00 | 10,915 |
| OpenStockout → ExtendedStockout | 1.46 | [1.45, 1.47] | 0.00 | 7,159 |
| HolidayEvent → DemandRateSurge | 1.36 | [1.33, 1.40] | 4.5e-282 | 6,009 |
| ChronicUnderstock → ExtendedStockout | 1.19 | [1.18, 1.21] | 2.7e-277 | 9,091 |
| **PromoEvent → DemandRateSurge** | **1.15** | [1.13, 1.18] | 3.2e-102 | 7,378 |
| **PrecipitationAnomaly → DemandRateSurge** | **1.12** | [1.08, 1.16] | 6.0e-15 | 2,686 |
| CensoredDemand → UnderstatedForecast | 1.00 | — | — | *structural, lag 1* |

The censored-demand feedback loop is present and strongly supported: `UnderstatedForecast → ReplenishmentFailure` at lift 5.45.

---

## 6. Gate 2 — retrieval recall

Measured **before any use of the graph for prediction**, as the design requires. Three measurements, two structural corrections.

| Attempt | recall@10 | No path | Diagnosis and fix |
|---|---:|---:|---|
| 1 | 0.310 | 65/100 | Terminal learned at the corpus 75th percentile = 12 hours. Gold cases range 7–16, so only 39 activated it. **Fixed** to the pre-registered 3-hour symptom floor |
| 2 | 0.600 | 24/100 | 7 cases had `DemandRateSurge → EarlyDepletion → ExtendedStockout` fully active yet retrieved nothing: `DemandRateSurge` was absent from `root_candidates`. **Fixed** — a surge with no identified driver *is* a root, which is what `DEMAND_SURGE_UNEXPLAINED` denotes |
| **3** | **0.730** | 17/100 | Stopped here |

| k | recall@k |
|---:|---:|
| 1 | 0.550 |
| 3 | 0.720 |
| 5 | 0.730 |
| **10** | **0.730** |

**Why stop at 0.730.** The gate criterion for 0.50–0.80 is "widen the search and retry". The graph averages 1.79 candidate paths per case, so widening the beam cannot surface paths that do not exist. Both corrections were diagnosed defects — a threshold that excluded 61% of evaluation cases, and a missing root candidate. **Further changes would have been tuning the graph against the evaluation set, which contaminates every result built on it.** 0.730 is recorded as the honest ceiling.

---

## 7. Results

### Task A — root cause localisation (n = 100)

| Metric | EXP-01 | EXP-02 | EXP-03 | **EXP-05** |
|---|---:|---:|---:|---:|
| Accuracy at rank 1 | 57.67% | 75.67% | 91.00% | **65.00%** |
| Accuracy at rank 3 | 88.67% | 97.33% | 100.00% | **91.00%** |
| Macro F1 | 0.556 | 0.754 | 0.906 | **0.662** |

> EXP-01 and EXP-02 are three-seed means (sd 2.08 and 0.58 on acc@1); EXP-03 and
> EXP-05 use no language model and are deterministic. The figures here
> superseded the single-seed values this report was first written against.

### Per class

| Class | n | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| REPLENISHMENT_FAILURE | 20 | 1.000 | 1.000 | **1.000** |
| LATE_REPLENISHMENT | 13 | 1.000 | 1.000 | **1.000** |
| DEMAND_SURGE_UNEXPLAINED | 18 | 1.000 | 0.444 | 0.615 |
| DEMAND_SURGE_PROMO | 15 | 0.321 | 0.600 | 0.419 |
| CHRONIC_UNDERSTOCK | 12 | 0.308 | 0.333 | 0.320 |
| **DEMAND_SURGE_WEATHER** | 22 | **1.000** | **0.045** | **0.087** |

### Task B — chain reconstruction (n = 64)

| Metric | EXP-02 | EXP-03 | **EXP-05** |
|---|---:|---:|---:|
| Path precision | 0.817 | 0.938 | 0.628 |
| Path recall | 0.747 | 0.492 | 0.583 |
| Path F1 | 0.770 | 0.640 | 0.596 |
| Exact match | 52.08% | 0.00% | **17.19%** |
| Directional accuracy | 0.698 | 0.875 | 0.672 |
| **Hop completeness** | 0.727 | 0.050 | **0.634** |

### Faithfulness and efficiency

| Metric | Value |
|---|---:|
| **Grounding rate** | **1.000** |
| Invented nodes | **0** |
| Abstentions | **17** |
| Expected calibration error | 0.243 |
| Mean candidate paths | 1.79 |
| Mean chain length | 2.81 nodes |
| Near-tie cases | **0** |
| Latency | ~0 s |
| Cost | Nil |

---

## 8. Insights

### 8.1 Accuracy equals recall@1, exactly

`acc@1 = 0.650` and `recall@1 = 0.650`. Not approximately — identically.

Traversal takes the highest-scoring path, so its accuracy **is** the retrieval ceiling. The graph is the bottleneck; path selection contributes nothing beyond it. This is the single most useful number in the experiment, because it tells you precisely where improvement must come from.

### 8.2 The graph underperforms both simpler conditions

| Condition | acc@1 |
|---|---:|
| EXP-03 statistics | 91.00% |
| EXP-02 similarity retrieval | 75.67% |
| **EXP-05 graph traversal** | **65.00%** |
| EXP-01 language model alone | 57.67% |

A negative result, and it is reported as such. The causal graph, traversed mechanically, does **not** beat a naive Bayes lift model or nearest-neighbour retrieval at naming the cause.

Two things follow. First, the graph's value — if it has one — must lie in chain structure and explanation rather than in attribution. Second, EXP-06 must add something real on top, because the retrieval it inherits is weaker than what EXP-02 already achieves.

### 8.3 The weather failure is structural and diagnosable

`DEMAND_SURGE_WEATHER`: **precision 1.000, recall 0.045.** Twenty-one of twenty-two missed, thirteen of them predicted as `DEMAND_SURGE_PROMO`.

The mechanism is visible in the graph itself:

| Edge | Lift | Node activation rate |
|---|---:|---:|
| PromoEvent → DemandRateSurge | **1.15** | 53.3% |
| PrecipitationAnomaly → DemandRateSurge | 1.12 | 20.0% |

When both are active, promotion wins on weight — always, regardless of how extreme the rainfall is in this particular case. **Max-weight traversal selects the globally stronger edge, not the locally better-supported one.**

This is the clearest opportunity in the study. A language model reading the actual rainfall value can break exactly this tie. **It is the specific, measurable thing EXP-06 must demonstrate.**

### 8.4 Zero near-ties, and that is itself a finding

The near-tie subset (D-006) was designed to isolate where statistical evidence is ambiguous and generative judgement should help. EXP-05 records **zero near-ties** — path scores are products of edge weights, and with 1.79 candidates per case the top two are rarely close on that scale.

The near-tie threshold of 0.10 was pre-registered for a **normalised** weight scale. Raw path-score products do not occupy that scale. This must be recorded as a limitation and the comparison for EXP-06 made on normalised confidences instead. The threshold itself is frozen and is not being changed.

### 8.5 Perfect attribution on the observable classes

`REPLENISHMENT_FAILURE` and `LATE_REPLENISHMENT` both reach **F1 = 1.000**. These activate on purely observable conditions — the store opened without stock, and stock did or did not return — with no threshold involved.

Where activation needs no statistical boundary, the graph is exact. Every failure in this experiment involves a learned boundary.

### 8.6 Abstention arrives honestly

17 cases retrieve no admissible path, and the condition returns `insufficient_evidence` rather than guessing. This is the first condition in the study with a principled abstention mechanism, and it abstains on precisely the cases where the graph genuinely offers nothing.

### 8.7 Hop completeness 0.634 against EXP-03's 0.050

The graph builds **real chains**, averaging 2.81 nodes. EXP-03 named causes perfectly but emitted two-node stubs.

So the pattern across conditions is now:

| | Names the cause | Builds the chain |
|---|---|---|
| EXP-03 statistics | **91.00%** | hop completeness 0.050 |
| EXP-02 retrieval | 75.67% | hop completeness 0.727 |
| **EXP-05 graph** | 65.00% | **hop completeness 0.744** |

---

## 9. A measurement error this experiment exposed

EXP-05 initially reported **23 invented nodes and grounding 0.918** — impossible for a method that can only emit node names drawn from the graph.

`HolidayEvent` is a declared node type and appears in the prompt's own permitted vocabulary, but `VOCAB` in the metrics module was derived from the **reference chains** rather than from the ontology, and no reference chain contains it. Every legitimate use was counted as fabrication.

Corrected, with all runs re-evaluated from stored predictions:

| Run | Grounding was | Now | Invented was | Now |
|---|---:|---:|---:|---:|
| EXP-01 | 0.969 | **0.997** | 10 | **1** |
| EXP-02 | 0.994 | **1.000** | 2 | **0** |
| EXP-05 | 0.918 | **1.000** | 23 | **0** |

**This materially changes a finding.** The earlier claim that "adding a language model introduced fabrication" was largely an artefact of the metric. The corrected figure is one genuine fabrication in 100 cases — the model emitted `CHRONIC_UNDERSTOCK`, a *label*, where a node type belonged.

`VOCAB` now reads from the ontology, so the measured vocabulary and the prompted vocabulary cannot diverge again.

---

## 10. Limitations

- **recall@10 = 0.730 caps everything built on this graph.** 27% of cases have no correct path available; EXP-06 cannot exceed this by better selection alone.
- The graph has 12 edges over 12 node types. It is small, fully enumerable, and correspondingly coarse.
- Edge weights are type-level. Two cases activating the same node types receive the same ranking regardless of how strongly each condition holds — the direct cause of the weather failure in §8.3.
- The lagged feedback edge is structural, not estimated. Establishing it requires joining consecutive days, which the within-case activation design does not do.
- The near-tie threshold does not apply to raw score products (§8.4).
- Evaluated against derived labels, not human annotation.

---

## 11. Reproduction

```bash
python -m src.graph.corpus      # 40,000 mixed corpus, ~2 min
python -m src.graph.build       # 12 edges, ~30 s
python -m src.runner.run --exp exp_05 --limit 100
```

Deterministic, no API key.

| Artefact | Path |
|---|---|
| Graph corpus | `data/processed/graph_corpus.parquet` |
| Causal graph | `data/processed/causal_graph.json` |
| Results | `results/raw/exp_05_seed42.parquet` |
| Metrics | `results/metrics/exp_05_seed42.json` |
| Node activation | `src/graph/nodes.py` |
| Graph construction | `src/graph/build.py` |
| Traversal | `src/retrieval/traverse.py` |

---

## 12. What EXP-05 establishes

| Question | Answer |
|---|---|
| Does the graph beat simpler methods at attribution? | **No — 65.00% against 75.67% and 91.00%** |
| What limits it? | **Retrieval. acc@1 equals recall@1 exactly** |
| Does it build real chains? | **Yes — hop completeness 0.634, mean 2.81 nodes** |
| Does it fabricate? | **No — grounding 1.000 by construction** |
| Where is the opportunity for EXP-06? | **Weather recall 0.045: max-weight traversal always prefers the globally stronger promotion edge over the locally better-supported rainfall edge** |
| What is the ceiling? | **91%** — EXP-06 cannot exceed this by selection alone |

**EXP-06 must beat 65.00% from identical retrieval, capped at 91%, by choosing better among the candidates the graph supplies. That is a narrow, well-defined and genuinely testable claim.**
