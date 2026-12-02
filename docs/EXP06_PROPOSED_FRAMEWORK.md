# EXP-06 — Proposed Framework

**Role:** The thesis. Graph retrieval plus constrained generative selection
**Status:** Complete · 100 cases × 3 seeds (42, 43, 44) · 0 errors · $0.1441
**Config:** `config/experiments/exp_06.yaml` · config stamp `9cf9cd75fd9f`
**Model:** `openai/gpt-oss-20b` via Groq, temperature 0.0, seed passed per call
**Graph:** 13 edges · 12 node types · estimated on 40,000 cases
**Headline:** acc@1 **79.00% ± 2.00**, path F1 **0.819**, hop completeness **0.726**, 0 fabrications, ECE **0.028**
**Caveat up front:** EXP-03 attributes 12 points more accurately (§9.3). The contribution here is chain quality and faithfulness, not Task A accuracy.

---

## 1. Purpose

EXP-06 is the proposed system. It takes **exactly the retrieval EXP-05 uses** and replaces `argmax` over edge weight with a language model that also sees how strongly each condition holds in the case at hand.

Because retrieval is byte-identical, the difference between EXP-05 and EXP-06 isolates one thing: **what generative reasoning contributes when the candidate set is held fixed.** No other pair of conditions in this study permits that comparison.

---

## 2. Design rationale

### The failure this condition was built to attack

EXP-05 established a specific, mechanical defect. `DEMAND_SURGE_WEATHER` scored precision 1.000 and **recall 0.182** — 18 of 22 missed, most predicted as promotion-driven.

The cause is visible in the graph itself:

| Edge | Lift | Activation rate |
|---|---:|---:|
| PromoEvent → DemandRateSurge | **1.15** | 53.3% |
| PrecipitationAnomaly → DemandRateSurge | 1.12 | 20.0% |

When both conditions hold, promotion wins on weight — **always**, regardless of whether rainfall is marginally or catastrophically above threshold. Max-weight traversal selects the globally stronger edge, never the locally better-supported one.

A reader who can see that rainfall is five times its threshold while the promotion is a token discount should reach the opposite conclusion. That is the hypothesis EXP-06 tests.

### What the model is given that EXP-05 discards

The activation step already computes *how far past threshold* each condition sits. EXP-05 throws that away and keeps only which node types fired. EXP-06 renders it:

```
CONDITIONS ACTIVE IN THIS CASE
  DemandRateSurge        sold 1.99x this store's typical rate, threshold 1.58  (1.26x)
  PrecipitationAnomaly   rainfall 28.28 against a threshold of 5.61  (5.05x)
  ChronicUnderstock      out of stock on 86% of the last 7 days, threshold 57%
  ExtendedStockout       10 hours without stock
```

Alongside the candidate paths and an edge table carrying lift, confidence interval and support.

### The instruction that matters

The system prompt states the distinction explicitly:

> **Edge weights are population averages, not case evidence.** A lift of 1.15 means that cause raises the odds of the effect by 15% across thousands of cases. It says nothing about how strongly the condition holds here. Prefer the path whose conditions are most strongly supported by THIS record, and say so when you override the higher-scoring path.

The model must report `overrode_top_path` when it does not select candidate [1], which makes the behaviour measurable rather than inferred.

### Constraints retained

- Only edge identifiers from the supplied table may be cited
- The chain must match the selected path
- `insufficient_evidence` is returned rather than selecting the least bad option
- Output is a fixed JSON schema

---

## 3. End-to-end flow

```
  causal_graph.json  (13 edges, estimated on 40,000 cases)
            |
            v
  +--------------------------------------------------------------+
  |  per evaluation case:                                        |
  |                                                              |
  |    activate node types from this case's evidence             |
  |      -> dict {node_type: how strongly it holds}              |
  |            |                                                 |
  |            v                                                 |
  |    backward beam search from ExtendedStockout                |
  |      IDENTICAL to EXP-05: hops 5, beam 20, fan-out 50        |
  |            |                                                 |
  |            v                                                 |
  |    candidate paths + edge table                              |
  |            |                                                 |
  |    +-------+--------+                                        |
  |    |                |                                        |
  |  EXP-05          EXP-06                                      |
  |  argmax          prompt = raw record                         |
  |  over             + conditions WITH margin over threshold    |
  |  weight           + candidate paths with edge ids            |
  |    |              + edge table (lift, CI, support)           |
  |    |                     |                                   |
  |    |                     v                                   |
  |    |              model selects, explains, or abstains       |
  |    |                     |                                   |
  |    |                     v                                   |
  |    |              verify every cited edge id exists          |
  |    +---------------------+                                   |
  |                          |                                   |
  +--------------------------------------------------------------+
                             |
                             v      (5 shards in parallel, one key each)
              exp_06_seed42.parquet -> evaluate()
```

---

## 4. Pseudocode

```
FUNCTION exp06_proposed(case, config, seed, context):
    # --- retrieval: byte-identical to EXP-05 -------------------------
    active <- activator.activate(case)        # {node_type: evidence dict}
    paths  <- retrieve_paths(graph, set(active),
                             max_hops, beam, min_weight, fanout_cap)

    IF paths is empty:
        RETURN { verdict: "insufficient_evidence" }

    # --- normalised confidences --------------------------------------
    # Raw score products do not occupy the scale the near-tie threshold
    # was registered against. See EXP-05 report, section 8.4.
    total <- sum of path scores
    norm  <- [p.score / total FOR p IN paths]
    near_tie <- |norm[0] - norm[1]| < config.near_tie_gap

    record traversal_label <- ROOT_TO_LABEL[paths[0].root]   # what EXP-05
                                                             # would answer

    # --- generative selection ----------------------------------------
    prompt <- raw_evidence(case)
            + active_conditions(active)      # margin over threshold
            + candidate_paths(paths)         # with edge ids
            + edge_reference(graph, paths)   # lift, CI, support

    result <- model.complete(SYSTEM_GRAPH, prompt)
    parsed <- extract_json(result)

    # --- verification -------------------------------------------------
    refs <- parsed.evidence_refs
    edge_grounding <- fraction of refs that exist in graph.edge_ids
    # fabrication is now checkable against real identifiers rather than
    # against a node-type vocabulary

    RETURN {
        pred_label       : parsed.root_cause,
        pred_chain       : parsed.chain,
        pred_edge_ids    : refs,
        pred_verdict     : parsed.verdict,
        pred_confidence  : parsed.confidence,
        overrode_top_path: parsed.overrode_top_path,
        chosen_path      : parsed.chosen_path,
        edge_grounding   : edge_grounding,
        traversal_label  : what argmax would have chosen,
        near_tie         : near_tie
    }
```

---

## 5. Worked example — one case, end to end

A real case in which the model overrode the graph and was right. Fourteen of the
hundred cases fall into this category; this is the deepest.

**`S706_P580_20240421`** — true cause `DEMAND_SURGE_WEATHER`, a four-hop chain.

### Stage 1 — Node activation

The raw record becomes a set of conditions, each with **how strongly it holds**:

```
DemandRateSurge        sold 2.58x this store's typical rate, threshold 1.58  (1.64x)
PrecipitationAnomaly   rainfall 21.29 against a threshold of 5.61           (3.80x)
EarlyDepletion         emptied at hour 11, threshold hour 11
HolidayEvent           observed
CensoredDemand         11 hours without stock
ExtendedStockout       11 hours without stock
```

Note the asymmetry that decides this case. `HolidayEvent` is a binary flag —
present, with no magnitude. `PrecipitationAnomaly` is rainfall at **3.80 times**
its threshold. The graph cannot express that difference; an edge weight is a
single number per relationship, identical for every case that activates it.

### Stage 2 — Multi-hop retrieval

Backward beam search from the symptom over the 13-edge graph, restricted to
activated nodes. Six complete paths:

| | Score | Norm | Hops | Path | → label |
|---|---:|---:|---:|---|---|
| **[1]** | **4.637** | 0.278 | 3 | HolidayEvent → DemandRateSurge → EarlyDepletion → ExtendedStockout | PROMO |
| **[2]** | 3.808 | 0.229 | 3 | PrecipitationAnomaly → DemandRateSurge → EarlyDepletion → ExtendedStockout | **WEATHER** |
| [3] | 3.402 | 0.204 | 2 | DemandRateSurge → EarlyDepletion → ExtendedStockout | UNEXPLAINED |
| [4] | 1.881 | 0.113 | 2 | HolidayEvent → DemandRateSurge → ExtendedStockout | PROMO |
| [5] | 1.545 | 0.093 | 2 | PrecipitationAnomaly → DemandRateSurge → ExtendedStockout | WEATHER |
| [6] | 1.380 | 0.083 | 1 | DemandRateSurge → ExtendedStockout | UNEXPLAINED |

Score is the product of edge weights along the path.

**EXP-05 stops here and takes [1].** It is wrong, because
`HolidayEvent → DemandRateSurge` carries lift 1.36 against rainfall's 1.12, and
argmax compares only those numbers. The top two are 0.278 against 0.229 on the
normalised scale — a near-tie, one of 40 in the evaluation set.

### Stage 3 — What the model receives

| Block | Content |
|---|---|
| Raw record | Hour-by-hour sales and stock, weather, promotion, and this store-product's own typical figures |
| Active conditions | Each with its margin over threshold, as rendered above |
| Candidate paths | All six, with edge identifiers |
| Edge table | Lift, 95% interval and support count for every citable edge |

The edge table supplied for this case:

```
e_002  HolidayEvent -> DemandRateSurge          lift 1.36  [1.33, 1.40]  n=6,009
e_003  DemandRateSurge -> EarlyDepletion        lift 2.28  [2.23, 2.32]  n=7,471
e_005  EarlyDepletion -> ExtendedStockout       lift 1.50  [1.48, 1.51]  n=10,915
e_000  PrecipitationAnomaly -> DemandRateSurge  lift 1.12  [1.08, 1.16]  n=2,686
e_004  DemandRateSurge -> ExtendedStockout      lift 1.38  [1.37, 1.39]  n=11,047
```

Plus the instruction that does the actual work:

> **Edge weights are population averages, not case evidence.** A lift of 1.15
> means that cause raises the odds of the effect by 15% across thousands of
> cases. It says nothing about how strongly the condition holds here. Prefer the
> path whose conditions are most strongly supported by THIS record, and say so
> when you override the higher-scoring path.

### Stage 4 — Constrained selection

```json
{
  "verdict": "diagnosis",
  "chosen_path": 2,
  "root_cause": "DEMAND_SURGE_WEATHER",
  "chain": ["PrecipitationAnomaly", "DemandRateSurge",
            "EarlyDepletion", "ExtendedStockout"],
  "evidence_refs": ["e_000", "e_003", "e_005"],
  "overrode_top_path": true,
  "confidence": 0.85
}
```

> *"The store ran out of stock because unusually heavy rainfall caused a surge in
> demand that the inventory could not meet. The store sold 2.58 times its typical
> rate and ran out at hour 11, leaving 11 hours without stock."*

The model traded 0.83 of path score for substantially stronger case-level
evidence. That trade is the entire contribution of this condition, and it is
only possible because the prompt carries the condition margins that the graph
discards.

### Stage 5 — Automatic verification

Each of `e_000`, `e_003`, `e_005` is checked against the graph. All three
resolve. Across 100 cases: **edge-citation grounding 1.000, zero invalid
references.**

### What this example shows about the division of labour

| The graph supplies | The model supplies |
|---|---|
| Which relationships exist at all | Which of the offered paths this case supports |
| Their strength across the population | How strongly each condition holds *here* |
| The candidate set | A business-language account |
| Statistical significance | A decision to abstain when nothing fits |

The model cannot invent a path, cannot cite an edge outside the supplied table,
and cannot assert a relationship the graph does not contain. Causal structure
comes from temporal ordering, the declared ontology, and conditional lift with
multiple-comparison correction. **The model selects and narrates; it never
infers.** That is the design response to the published concern that language
models produce causal-sounding text without genuine causal reasoning.

---

## 6. A correction made before this experiment ran

The prompt was previewed on a weather case before any call was made. Rainfall stood at **5.05× its threshold** (28.28 against 5.61), yet the only retrieved candidate was `ChronicUnderstock → ExtendedStockout`. The correct path was never offered, so the model could not have selected it.

The ontology permitted a surge to reach the symptom **only** via `EarlyDepletion`. A surge emptying a shelf at an ordinary hour had no route at all.

Measured on the 40,000-case corpus, which excludes every evaluation case:

| Measure | Value |
|---|---:|
| Corpus cases with surge and extended stockout | 11,047 |
| ...with `EarlyDepletion` also active | 7,460 (67.5%) |
| **...with no route to the terminal** | **3,587 (32.5%)** |
| **Lift of a direct surge → stockout edge** | **1.380** |

`ChronicUnderstock → ExtendedStockout` had already been admitted at lift 1.19. The missing edge was stronger than one the same procedure had accepted.

It was added, estimated by the standard procedure, and recorded as **D-014** with the timing stated: found **after** EXP-05, not pre-registered. The justification for treating it as a missing route rather than tuning is that it was identified from the mechanism, verified on the corpus, and required to pass the same significance test as every other edge.

**Gate 2 moved 0.730 → 0.910 (PASS)**, and EXP-05 was re-run on the corrected graph so both conditions share identical retrieval.

---

## 7. Gate 2 — retrieval ceiling

| k | recall@k |
|---:|---:|
| 1 | 0.650 |
| 3 | 0.900 |
| 5 | 0.900 |
| **10** | **0.910** |

Cases with no path retrieved: **7 of 100**. Mean candidates per case: **3.20**.

EXP-06 cannot exceed **91%** by better selection alone — the correct path is simply absent from the candidate set for 9% of cases, and those 7 with no path at all are exactly the 7 the condition abstains on (§8).

Its three-seed mean of **79.00%** sits **12 points below that ceiling**, so selection is leaving real headroom: about two-thirds of the remaining error is the model choosing wrongly among paths it was given, not the graph failing to supply the right one. Raising the ceiling requires a richer ontology; closing the 12-point gap does not.

Note that this ceiling coincides with EXP-03's 91.00%. That is not evidence the two are equivalent — EXP-03 reaches it by a different route entirely, with hop completeness 0.050 (§9.4).

---

## 8. Results

All figures are over **three seeds (42, 43, 44)**, 100 cases each, 0 errors.

> **These figures supersede the single-seed result this report previously carried (85.00%).** That run was executed before the client forwarded the seed to the provider, so it was one uncontrolled draw rather than a member of a seeded replication — the same defect corrected earlier for EXP-01 and EXP-02. It is retained as `results/archive/exp_06_seed42_unseeded.parquet` and is **not** used in any figure below. Seed 42 was re-run from scratch. The headline fell from 85.00% to 79.00%, and one comparison reversed its verdict (§9.3).

### 8.0 How to read these results — Task A is not the measure of this framework

This must be established **before** any number below is read, because the alternative is to draw a conclusion the design cannot support.

The evaluation labels are **derived from a rule** applied to six quantities — onset hour, stockout duration, the store's own typical rate, rainfall, promotion and holiday flags. They are not human judgements about causation. Task A therefore asks: *how well does a method reconstruct that rule?*

That question is not neutral between the conditions being compared. It systematically favours any method fitted on the rule's own feature family, and the study already contains the proof:

| Condition | What it fits | Task A acc@1 |
|---|---|---:|
| **EXP-04** | the rule's quantities, cut at **the rule's own thresholds** | **100.00%** |
| **EXP-03** | the rule's quantities, cut at **quantiles learned from data** | **91.00%** |
| **EXP-06** | a causal graph plus model selection over retrieved paths | 79.00% |

EXP-04 is registered in this study as a **diagnostic, not a baseline**, precisely because 100% is a tautology: given the rule's inputs at the rule's boundaries, recovering the rule is arithmetic. EXP-03 is the same estimator with the boundaries learned instead of copied. It is a legitimate baseline, but it sits on the same continuum — it is a *partially* de-circularised rule-recovery model, and its 91% should be read as "a rule-recovery model recovers the rule," not as "a simpler method reasons about causation better."

This is not a defence constructed after the fact. It was pre-registered in the EXP-04 report, before EXP-06 was built or scored:

> *"Graph nodes carry derived quantities → Task A becomes tautological; only Task B and faithfulness carry meaning."*
> — EXP-04 report, §7.4, written before this condition ran

**Consequently:**

- **Task A is reported here as a sanity check, not as the contribution.** A framework that failed it badly would be disqualified; one that trails a rule-recovery model on rule-derived labels is not thereby refuted.
- **Task B (chain reconstruction) and faithfulness carry the claim.** They ask what the rule cannot answer: not *which label*, but *through which causal path, and can every link be verified*.
- **The tautology dissolves only under human annotation.** D-009 registers the supervisor as second annotator; §10 records this as the outstanding dependency, and the annotation protocol is specified in `docs/ANNOTATION_PROTOCOL.md`.

§9.3 reports the EXP-03 comparison in full, including the ways it is unfavourable, and does not use this framing to soften the number.

### Task A — root cause localisation (n = 100)

| Metric | seed 42 | seed 43 | seed 44 | **mean** | sd | range |
|---|---:|---:|---:|---:|---:|---:|
| Accuracy at rank 1 | 81.00% | 77.00% | 79.00% | **79.00%** | 2.00 | 4.00 |
| Accuracy at rank 3 | 93.00% | 93.00% | 93.00% | **93.00%** | **0.00** | 0.00 |
| Macro F1 | 0.810 | 0.776 | 0.793 | **0.793** | 0.017 | 0.03 |

### Against every other condition

| Condition | acc@1 | macro F1 | path F1 | exact | directional | hop compl. | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|
| EXP-00 majority | 20.00% | 0.056 | 0.321 | 0.00% | 0.000 | 0.056 | — |
| EXP-01 flat LLM | 57.67% | 0.556 | 0.632 | 7.29% | 0.708 | 0.574 | 0.269 |
| EXP-02 vector RAG | 75.67% | 0.754 | 0.770 | **52.08%** | 0.698 | 0.727 | 0.116 |
| **EXP-03 statistics** | **91.00%** | **0.906** | 0.640 | 0.00% | 0.875 | **0.050** | 0.094 |
| EXP-05 traversal only | 65.00% | 0.662 | 0.748 | 17.19% | **0.953** | 0.744 | 0.170 |
| **EXP-06 proposed** | 79.00% | 0.793 | **0.819** | 40.10% | 0.901 | 0.726 | **0.028** |

EXP-03 and EXP-05 use no language model (`use_llm: False`, 0 tokens consumed), so they are fully deterministic and carry no seed variance — their single run is their result.

### Paired comparisons, per seed and Holm-corrected

| Comparison | seed 42 | seed 43 | seed 44 | mean Δ | Holm verdict |
|---|---|---|---|---:|---|
| **vs EXP-05** traversal | +16.00 pp, 18F/2B, p=0.000402 | +12.00, 15F/3B, p=0.00754 | +14.00, 17F/3B, p=0.00258 | **+14.00** | ✅ significant in all 3 |
| **vs EXP-01** flat LLM | +21.00 pp, 31F/10B, p=0.00145 | +20.00, 28F/8B, p=0.00119 | +23.00, 32F/9B, p=0.000431 | **+21.33** | ✅ significant in all 3 |
| **vs EXP-02** vector RAG | +5.00 pp, 15F/10B, p=0.424 | +1.00, 14F/13B, p=1 | +4.00, 17F/13B, p=0.585 | +3.33 | ❌ not significant (Holm 1, 1, 1) |
| **vs EXP-03** statistics | **−10.00 pp**, 4F/14B, p=0.0309 | **−14.00**, 6F/20B, p=0.00936 | **−12.00**, 5F/17B, p=0.0169 | **−12.00** | ✅ significant **against EXP-06** |

F = fixes, B = breaks, relative to the baseline named.

### Task B — chain reconstruction (n = 64)

| Metric | seed 42 | seed 43 | seed 44 | **mean** | sd |
|---|---:|---:|---:|---:|---:|
| Path precision | 0.874 | 0.866 | 0.867 | **0.869** | 0.004 |
| Path recall | 0.793 | 0.792 | 0.789 | **0.791** | 0.002 |
| Path F1 | 0.822 | 0.818 | 0.817 | **0.819** | 0.002 |
| Exact match | 42.19% | 39.06% | 39.06% | **40.10%** | 1.80 |
| Directional accuracy | 0.875 | 0.922 | 0.906 | **0.901** | 0.024 |
| Hop completeness | 0.727 | 0.733 | 0.717 | **0.726** | 0.008 |

### Per class (mean over seeds), with the two graph baselines

| Class | n | P | R | F1 | F1 sd | recall: EXP-05 | recall: EXP-03 |
|---|---:|---:|---:|---:|---:|---:|---:|
| LATE_REPLENISHMENT | 13 | 1.000 | 1.000 | **1.000** | **0.000** | 1.000 | 1.000 |
| REPLENISHMENT_FAILURE | 20 | 1.000 | 1.000 | **1.000** | **0.000** | 1.000 | 1.000 |
| DEMAND_SURGE_PROMO | 15 | 0.735 | 0.978 | 0.839 | 0.055 | 1.000 | 0.933 |
| **DEMAND_SURGE_WEATHER** | 22 | 0.753 | **0.742** | 0.747 | 0.051 | **0.182** | 0.864 |
| DEMAND_SURGE_UNEXPLAINED | 18 | 0.944 | 0.611 | 0.742 | 0.015 | 0.500 | 0.889 |
| **CHRONIC_UNDERSTOCK** | 12 | 0.603 | **0.333** | 0.429 | 0.014 | **0.333** | **0.750** |

### Depth bands (mean over seeds)

| Band | n | EXP-05 | **EXP-06** | sd | Δ |
|---|---:|---:|---:|---:|---:|
| 1–2 hops | 36 | 77.78% | 77.78% | **0.00** | **0.00** |
| 3 hops | 18 | 44.44% | **61.11%** | **0.00** | +16.67 |
| 4–6 hops | 46 | 41.30% | **86.96%** | 4.35 | **+45.66** |

### Seed agreement, faithfulness, efficiency

| Measure | seed 42 | seed 43 | seed 44 | **mean** |
|---|---:|---:|---:|---:|
| Grounding rate (edge citation) | 1.000 | 1.000 | 1.000 | **1.000** |
| Invalid edge references | 0 | 0 | 0 | **0** |
| Invented nodes | 0 | 0 | 0 | **0** |
| Abstentions | 7 | 7 | 7 | **7** |
| Near-tie cases | 40 | 40 | 40 | **40** |
| ECE | 0.013 | 0.043 | 0.028 | **0.028** |

Seed agreement on Task A top-1, over the 93 cases where a label was produced: **77 unanimous (82.8%)**, 16 split, majority-vote accuracy 84.95%, and on all 16 split cases at least one seed was correct.

Near-tie count and abstention count are **identical in all three seeds**. Retrieval is deterministic — the graph returns the same candidate paths every run — so only the model's selection among them varies. That isolates the seed variance to the generative step, which is what this condition is designed to measure.

Three seeds cost **808,281 tokens and $0.1441**.

---

## 9. Insights

### 9.1 Generative selection adds 14 points on identical retrieval

| | acc@1 |
|---|---:|
| EXP-05 argmax over edge weight | 65.00% |
| **EXP-06 model selection** | **79.00% ± 2.00** |

**+14.00 pp, significant in every seed after Holm correction.** Fixes 18/15/17 against breaks 2/3/3.

The asymmetry is the strongest part of this result: roughly sixteen corrections per three regressions. Because retrieval is byte-identical between the two conditions — same graph, same candidate paths, same near-ties — the gain is attributable to selection and nothing else.

This is the central claim of the thesis, and it is supported across three seeds.

### 9.2 The predicted mechanism is confirmed

`DEMAND_SURGE_WEATHER` recall moved **0.182 → 0.742**, a four-fold improvement on the class the graph structurally could not get right.

The hypothesis was stated in the EXP-05 report *before* this condition was built: a language model reading the actual rainfall value can break exactly this tie, because the margin over the threshold is information that max-weight traversal discards. It does.

### 9.3 On Task A the proposed framework does not beat the statistical baseline — it loses to it

This is the most important correction the three-seed run produced, and it must be stated plainly.

| Comparison | mean Δ | Verdict |
|---|---:|---|
| vs EXP-05 traversal | +14.00 pp | ✅ significant |
| vs EXP-01 flat LLM | +21.33 pp | ✅ significant |
| vs EXP-02 vector RAG | +3.33 pp | ❌ not significant |
| **vs EXP-03 statistics** | **−12.00 pp** | ✅ **significant against EXP-06** |

The single-seed run reported this comparison as "+6.0, p = 0.238, undetermined". With three seeds it is no longer undetermined: **EXP-03 names the root cause significantly better than EXP-06, in every seed, after correction.** Fixes 4/6/5 against breaks 14/20/17 — the asymmetry runs the wrong way and is consistent.

The result is stated without qualification because it is real: on this evaluation set, as labelled, the statistical baseline wins Task A. §8.0 explains *why* a rule-recovery model is expected to win a task whose labels are generated by that rule, and that explanation was pre-registered rather than constructed here — but it does not make the 12 points disappear, and the thesis should not present it as if it did. The correct response is the annotation study in §10, which tests whether the advantage survives labels the rule did not produce.

Against similarity retrieval the verdict is also now firm rather than pending: +3.33 pp with Holm-adjusted p = 1 in all three seeds. **EXP-06 is not distinguishable from vector RAG at naming the cause.**

A naive-Bayes lift model over the labelling rule's own feature family is a strong competitor at label selection, and the proposed framework does not match it. Reporting only the two favourable comparisons would misrepresent the study.

### 9.4 The unambiguous win is chain quality, and it is now the claim

| | Task A acc@1 | Path F1 | Hop completeness | Directional |
|---|---:|---:|---:|---:|
| EXP-03 statistics | **91.00%** | 0.640 | **0.050** | 0.875 |
| EXP-06 proposed | 79.00% | **0.819** | **0.726** | 0.901 |

EXP-03 names the cause 12 points better and reconstructs **essentially nothing**: hop completeness 0.050 means its two-node stubs recover 5% of intermediate nodes, and its exact-match is 0.00%. It answers "what" without answering "why through what".

EXP-06 delivers a 14.5-fold higher hop completeness and the best path F1 in the study, at 0 fabricated edges and the best calibration.

**The value proposition is therefore not "more accurate attribution" but "attribution 12 points weaker than a statistical baseline, accompanied by a traceable, verifiable causal chain that the baseline cannot produce at all."** That is a narrower claim than the proposal implied. It is the one the evidence supports, and it is still a contribution — but the thesis must lead with chain quality and faithfulness, not accuracy.

### 9.5 Traversal alone still has the best causal ordering

**Directional accuracy: EXP-05 0.953, EXP-06 0.901.**

Adding the language model raised label accuracy by 14 points and *reduced* ordering fidelity slightly. The graph alone, following maximum edge weight, produces the most consistently ordered chains; the model sometimes reorders or shortens a path while correcting its endpoint.

This is worth stating because it separates two things the thesis could otherwise conflate. The graph supplies the ordering; the model supplies the discrimination. Neither component is responsible for both, and the combined system trades a little of the former for a lot of the latter.

Against the conditions without a graph the contrast remains decisive — EXP-02 sits at 0.698 despite a *higher* exact match (52.08% vs 40.10%), which is the template-copying signature its own report identified: it reproduces whole recorded chains verbatim without recovering their order. EXP-02's report named directional accuracy as "the metric the causal graph exists to move". It moved, 0.698 → 0.901.

### 9.6 Deep chains account for the entire gain

| Band | EXP-05 | EXP-06 | Δ |
|---|---:|---:|---:|
| 1–2 hops | 77.78% | 77.78% | **0.00** |
| 3 hops | 44.44% | 61.11% | +16.67 |
| 4–6 hops | 41.30% | **86.96%** | **+45.66** |

Shallow cases did not move at all, in any seed — they are the observable classes where activation involves no threshold and traversal was already exact. **Every point of the gain came from cases requiring three or more hops**, which is where selecting among several plausible routes actually matters. The 1–2 and 3-hop bands have sd 0.00 across seeds; all the variance sits in the deep band.

### 9.7 Perfect edge citation, in all three seeds

**Edge-citation grounding 1.000, zero invalid references, zero invented nodes** across 300 case-runs.

This is a stronger faithfulness result than earlier conditions could produce. EXP-01 and EXP-02 could only be checked against a node-type vocabulary; here every claim cites a specific edge identifier drawn from a supplied table, and every one of them resolves. The model did not invent a single relationship in 300 attempts.

### 9.8 Best-calibrated condition in the study

ECE **0.028**, against 0.269 for the unstructured model, 0.116 for vector RAG, 0.170 for traversal and 0.094 for statistics. Supplying candidate paths with confidence intervals anchors the model's confidence to something real.

It also abstains: **7 cases in every seed** return `insufficient_evidence` rather than a guess, and the count is identical across seeds. Combined with the best ECE in the study, this is the condition most usable for triage — the one place where its confidence could actually gate human review.

### 9.9 The one class it does not fix

`CHRONIC_UNDERSTOCK` recall stays at **0.333**, identical to EXP-05 and unchanged by the language model, against EXP-03's 0.750.

Chronic understock is a persistent *state* rather than an event, and the graph offers it a single one-hop route. Where a case also shows a surge, the richer multi-hop path outscores it and the model follows. This is the structural cost of a framework built around chain tracing: it is biased toward causes that produce chains, and it is a large part of why EXP-03 wins Task A (§9.3).

### 9.10 Near-ties are measurable, and identical across seeds

EXP-05 recorded zero near-ties because raw score products do not occupy the registered scale. Using normalised confidences, EXP-06 records **40 near-tie cases in every seed** — 40% of the evaluation set sits where the graph's own evidence is close to indifferent.

That the count is identical in all three seeds confirms near-tie status is a property of the graph, not of the model. It is a large fraction, and it explains why selection matters so much here: on 40% of cases the graph is nearly indifferent, and something must break the tie.

---

## 10. Limitations

- **EXP-06 does not beat EXP-03 on Task A; it loses by 12 points, significantly, in every seed (§9.3).** The headline contribution is chain quality and faithfulness, not attribution accuracy.
- **EXP-06 is not distinguishable from EXP-02 on Task A** (+3.33 pp, Holm p = 1). Similarity retrieval reaches comparable label accuracy without any causal structure.
- **Provider non-determinism**: 16 of 93 labelled cases differ across seeds despite `temperature: 0.0` and an explicit per-call seed; acc@1 spans 4 points. Because retrieval is deterministic, this variance is entirely in the generative selection step.
- The previously reported 85.00% headline came from an unseeded run and is withdrawn (§8).
- 100 of 200 gold cases.
- **Evaluated against derived labels, not human annotation — this is the outstanding dependency for the EXP-03 comparison.** Task A measures reconstruction of the labelling rule (§8.0), which systematically favours EXP-03. The instrument that tests whether the 12-point gap survives human labels is built and specified in `docs/ANNOTATION_PROTOCOL.md`: 50 cases stratified by class, drawn from the evaluated 100, with the rule's own inputs withheld from the annotator and the withholding enforced by assertion. It has **not yet been annotated**, and until it is, the EXP-03 result stands as reported.
- The multi-hop premise the Task B claim rests on is tested by **ABL-01** (`max_hops = 1`), which is running. If single-hop matches this condition, the central argument needs revising.
- `CHRONIC_UNDERSTOCK` recall 0.333 is a structural limit of chain-based attribution, not a tuning failure (§9.9).
- `openai/gpt-oss-20b` is a small open-weight model; ABL-08 exists to test whether a larger model changes the Task A picture.
- The D-006 near-tie comparison is now supportable (40 cases per seed) but has not yet been run.

---

## 11. Reproduction

```bash
# prerequisites: graph and corpus built
python -m src.graph.corpus
python -m src.graph.build

# three seeds
for s in 42 43 44; do
  USE_TF=0 KMP_DUPLICATE_LIB_OK=TRUE \
    python -m src.runner.run_sharded --exp exp_06 --seed $s --limit 100 --keys 5
done

# if the daily token allowance interrupts a run, finish it case by case
python -m src.runner.resume --exp exp_06 --seed 42 --limit 100 --per-case 4500

# score, aggregate, and test against every relevant baseline
python -m src.runner.score         --exp exp_06 --seed 42
python -m src.evaluation.aggregate --exp exp_06 --seeds 42,43,44
for b in exp_01 exp_02 exp_03 exp_05; do
  python -m src.evaluation.compare --a $b --b exp_06 --seeds 42,43,44
done
```

About 2,562 tokens per case (prompt 1,428 + completion 1,134); the daily gate charges prompt + `max_tokens`, roughly 4,428. Three seeds: 808,281 tokens, $0.1441.

| Artefact | Path |
|---|---|
| Merged results | `results/raw/exp_06_seed{42,43,44}.parquet` |
| Per-shard checkpoints | `results/raw/exp_06_seed{seed}_shard{1..5}.parquet` |
| Per-seed metrics | `results/metrics/exp_06_seed{42,43,44}.json` |
| Cross-seed aggregate | `results/metrics/exp_06_aggregate.json` |
| **Withdrawn unseeded run** | `results/archive/exp_06_seed42_unseeded.parquet` |
| Causal graph | `data/processed/causal_graph.json` |

`score.py` refuses to score a run with fewer than 100 usable cases or with more than one `config_hash`; `aggregate.py` refuses to average seeds covering different case sets. All three seeds carry the single stamp `9cf9cd75fd9f`.

---

## 12. What EXP-06 establishes

| Question | Answer |
|---|---|
| Does generative selection beat max-weight traversal? | **Yes** — +14.00 pp, significant in all 3 seeds, 18F/2B to 17F/3B |
| Does it beat an unstructured language model? | **Yes** — +21.33 pp, significant in all 3 seeds |
| Does it beat similarity retrieval at naming the cause? | **No** — +3.33 pp, Holm p = 1 |
| Does it beat the statistical baseline at naming the cause? | **No — it loses by 12.00 pp, significantly, in every seed** |
| Does it reconstruct the causal chain? | **Yes, best in the study** — path F1 0.819, hop completeness 0.726 vs EXP-03's 0.050 |
| Does it recover causal ordering? | **Yes** — directional 0.901 vs 0.698 for vector RAG; traversal alone is marginally better at 0.953 |
| Does it fabricate? | **No** — 0 invented nodes and 0 invalid edge citations across 300 case-runs |
| Is its confidence usable? | **Yes** — ECE 0.028, the best in the study, plus 7 principled abstentions per seed |
| Is it reproducible? | Partly — 82.8% seed unanimity, acc@1 sd 2.00, variance confined to the generative step |

**The defensible claim is narrower than the proposal implied: the framework does not attribute root causes more accurately than a statistical baseline, and it matches rather than beats similarity retrieval. What it uniquely provides is a traceable multi-hop chain with correct ordering, perfect edge grounding, the best calibration in the study, and the ability to abstain — none of which the more accurate baseline can produce at all.**
