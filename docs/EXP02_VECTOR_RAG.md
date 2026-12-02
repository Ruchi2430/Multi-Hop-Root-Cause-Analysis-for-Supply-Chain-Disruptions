# EXP-02 — Similarity Retrieval (Vector RAG)

**Role:** Tests whether *similarity* retrieval is sufficient, or whether *structure* is required
**Status:** Complete · 100 cases × 3 seeds (42, 43, 44) · 0 errors · $0.1630
**Config:** `config/experiments/exp_02.yaml` · config stamp `9cf9cd75fd9f`
**Model:** `openai/gpt-oss-20b` via Groq, temperature 0.0, seed passed per call · embeddings `all-MiniLM-L6-v2`, run locally
**Headline:** acc@1 **75.67% ± 0.58**, +18.00 pp over EXP-01, significant in every seed

---

## 1. Purpose

EXP-02 adds retrieval to EXP-01 — but retrieval driven by **surface similarity**, not causal structure. For each case it finds the five most similar past cases whose causes are already recorded, and supplies them alongside the raw record.

It answers: **does retrieval help, and if so, is plain similarity enough?**

This is the condition the proposed framework must genuinely beat. If a causal knowledge graph cannot outperform nearest-neighbour lookup, the graph is not earning its complexity.

---

## 2. Design rationale

### Leakage discipline

The retrieval pool is built by **explicitly excluding every evaluation case** — 310,339 attributable cases reduced to 310,139, then proportionally sampled to 20,001. The exclusion is asserted at build time:

```python
assert not (set(pool.case_id) & gold_ids), "LEAKAGE: gold case in retrieval pool"
```

Without this the condition would retrieve the case being diagnosed and read its own answer.

### What is embedded

A compact **signature** rather than the full record, because similarity should reflect the operational shape of a case, not incidental text:

```
"stockout starting hour 10; 12 hours without stock; discount 1.00;
 promotion no; rainfall 3.2; temperature 18; weekday Saturday"
```

Signatures are constructed identically for pool and evaluation cases from the same precomputed fields, so no asymmetry is introduced.

### What the model receives

The same raw evidence as EXP-01, **plus** the five nearest neighbours with their similarity scores, recorded causes and recorded chains. The prompt states explicitly that neighbours are retrieved by surface similarity and may not share the underlying cause.

### Why no approximate index

Similarity is a dot product over 20,001 normalised 384-dimensional vectors — microseconds. An approximate index would add a dependency and a second OpenMP runtime for no benefit.

---

## 3. End-to-end flow

```
  retrieval_pool.parquet (20,001 cases, gold excluded)
            |
            v
  build signature for each pool case
            |
            v
  MiniLM encode -> 20,001 x 384 normalised vectors     [local, no API cost]
            |                                           [pre-warmed once in
            v                                            the main thread]
  +----------------------------------------------------------+
  |  for each of the 100 evaluation cases:                   |
  |                                                          |
  |    signature(case) -> encode -> query vector             |
  |            |                                             |
  |            v                                             |
  |    cosine similarity against all 20,001                  |
  |            |                                             |
  |            v                                             |
  |    take top 5 -> neighbours with label + recorded chain  |
  |            |                                             |
  |            v                                             |
  |    prompt = raw evidence + neighbours + vocabulary       |
  |            |                                             |
  |            v                                             |
  |    model -> JSON -> validate -> record                   |
  |                                                          |
  |    flag near_tie if top1 - top2 similarity < 0.10        |
  +----------------------------------------------------------+
            |
            v      (5 shards in parallel, one API key each)
  merge 5 shards -> exp_02_seed{seed}.parquet (100 rows)
            |
            v
  evaluate() -> Task A + Task B + depth bands + fabrication
            |
            v
  repeat for seeds 42, 43, 44
            |
            v
  aggregate -> mean +/- sd, per-class, depth bands, seed agreement
            |
            v
  paired tests vs EXP-00 and vs EXP-01, per seed + Holm
```

**Why the embedding step is pre-warmed.** `_load_index` is an `lru_cache` of size one and is not safe against several threads racing on a cold cache: each of the five shard workers would otherwise load the sentence-transformer and embed the whole pool separately. It is therefore built once in the main thread before any worker starts, and cached to disk between runs (§5).

**Why three seeds.** One seed is a single draw, not a result. `config/model.yaml` declares seeds 42, 43 and 44, and the reportable figure is the mean with its spread — which for this condition also turned out to be the evidence that retrieval stabilises the model (§7.8).

---

## 4. Pseudocode

```
FUNCTION build_index(embedding_model, top_k):
    pool       <- load retrieval_pool          # gold cases already excluded
    signatures <- [case_signature(c) FOR c IN pool]
    vectors    <- embed(signatures, normalise = TRUE)
    RETURN (model, pool, signatures, vectors)


FUNCTION case_signature(case):
    # Reads `onset` directly rather than re-deriving it, because the pool
    # stores scalars only. Identical construction for pool and gold.
    RETURN "stockout starting hour {onset}; {oos_hours} hours without stock;
            discount {d}; promotion {yes|no}; rainfall {r};
            temperature {t}; weekday {day}"


FUNCTION exp02_vector_rag(case, config, seed, context):
    model, pool, signatures, vectors <- context.index

    query  <- embed(case_signature(case), normalise = TRUE)
    scores <- vectors DOT query                     # cosine, all 20,001
    top    <- indices of the 5 highest scores

    neighbours <- []
    FOR i IN top:
        neighbours <- append {
            score     : scores[i],
            signature : signatures[i],
            label     : pool[i].derived_label,
            chain     : CANONICAL_CHAIN[pool[i].label]
        }

    user <- raw_evidence(case)
          + "SIMILAR PAST CASES WITH KNOWN CAUSES" + render(neighbours)
          + "These are retrieved by surface similarity. They may or may not
             share the same underlying cause. Weigh them against the record."
          + vocabulary + JSON schema

    result <- model.complete(system_prompt, user)
    row    <- parse and validate as in EXP-01

    row.near_tie <- |neighbours[0].score - neighbours[1].score| < 0.10
    RETURN row
```

---

## 5. Implementation notes

**Index pre-warmed in the main thread.** `lru_cache` is not safe against several threads racing on a cold cache. With five workers, each would otherwise load the model and embed the pool separately. The index is therefore built once before the pool is spawned. This applies to the resume path as well as a fresh run: `src/runner/resume.py` performs the same pre-warm, because a resumed pass spawns the same five workers.

**Pool embedding cached to disk.** Encoding 20,001 signatures takes about six minutes, and the in-process `lru_cache` dies with the process. Under a fragmented token allowance a run is resumed many times, so that cost was being paid repeatedly for a result that cannot change. The embeddings are now cached to `data/processed/embed_cache_<hash>.npy` (~30 MB, gitignored), which reduces a restart to ~27 s.

The cache key is a SHA-256 of the model name **and the signatures themselves**, not of the pool file. That is what makes reuse safe: if the pool changes, or if `render.case_signature` changes how a case is written, the signatures change, the key changes, and the cache misses. A stale cache cannot be silently reused, which matters because a wrong embedding would corrupt every retrieval without raising an error.

**Two environment issues resolved.**

| Problem | Cause | Fix |
|---|---|---|
| OpenMP double-initialisation abort | Anaconda links OpenMP twice (MKL and torch) | `KMP_DUPLICATE_LIB_OK=TRUE`, set before torch imports |
| TensorFlow DLL failure | `transformers` probes for a TF backend; the local TF install has a broken native DLL | `USE_TF=0`, `TRANSFORMERS_NO_TF=1` |

Only the torch backend is used; the TF probe was incidental.

**Pool rebuilt mid-study.** Deviation features were later added for EXP-03. The sampling is seeded, so the **case set is byte-identical** — verified by comparing case ids before and after. EXP-02's results are unaffected because signatures use only fields present in both versions.

---

## 6. Results

All figures are over **three seeds (42, 43, 44)**, 100 cases each, 0 errors. EXP-01 is quoted at its own three-seed mean so the comparison is like for like; both conditions therefore carry a spread, and neither column is a single draw.

### Task A — root cause localisation (n = 100)

| Metric | EXP-00 | EXP-01 (3 seeds) | seed 42 | seed 43 | seed 44 | **EXP-02 mean** | sd |
|---|---:|---:|---:|---:|---:|---:|---:|
| Accuracy at rank 1 | 20.00% | 57.67% | 76.00% | 76.00% | 75.00% | **75.67%** | 0.58 |
| Accuracy at rank 3 | 47.00% | 88.67% | 99.00% | 97.00% | 96.00% | **97.33%** | 1.53 |
| Macro F1 | 0.056 | 0.556 | 0.754 | 0.756 | 0.753 | **0.754** | 0.002 |

**Paired McNemar, exact, against EXP-01 seed for seed:**

| Seed | fixes | breaks | difference | 95% CI | p |
|---|---:|---:|---:|---:|---:|
| 42 | 27 | 11 | +16.00 pp | [+5.00, +28.00] | 0.0139 |
| 43 | 25 | 6 | +19.00 pp | [+9.00, +29.00] | 0.000878 |
| 44 | 30 | 11 | +19.00 pp | [+7.00, +31.00] | 0.00432 |

Holm-adjusted: 0.00263, 0.00865, 0.0139 — **significant in every seed**. Mean difference **+18.00 pp**.

Against the EXP-00 floor: +55.67 pp, fixes 55–56 and **breaks 0** in every seed, p < 6e-17 throughout.

Note the contrast with EXP-01, which broke nothing relative to EXP-00. Retrieval **does** break cases the bare model had right — 6 to 11 per seed. It is a large net gain, not a free one, and §7.6 identifies which class pays.

### Per class (mean over seeds)

| Class | n | Precision | Recall | F1 | F1 sd | vs EXP-01 |
|---|---:|---:|---:|---:|---:|---:|
| REPLENISHMENT_FAILURE | 20 | 0.968 | 1.000 | **0.984** | 0.014 | +0.151 |
| LATE_REPLENISHMENT | 13 | 1.000 | 0.949 | **0.973** | 0.023 | +0.138 |
| **DEMAND_SURGE_WEATHER** | 22 | 0.849 | 0.682 | **0.756** | 0.080 | **+0.594** |
| DEMAND_SURGE_PROMO | 15 | 0.653 | 0.711 | 0.681 | 0.033 | +0.191 |
| DEMAND_SURGE_UNEXPLAINED | 18 | 0.798 | 0.481 | 0.600 | 0.100 | +0.011 |
| **CHRONIC_UNDERSTOCK** | 12 | **0.411** | 0.750 | 0.530 | 0.028 | +0.103 |

### Task B — chain reconstruction (n = 64)

| Metric | EXP-01 (3 seeds) | seed 42 | seed 43 | seed 44 | **EXP-02 mean** | sd |
|---|---:|---:|---:|---:|---:|---:|
| Path precision | 0.687 | 0.824 | 0.818 | 0.808 | **0.817** | 0.008 |
| Path recall | 0.611 | 0.757 | 0.747 | 0.736 | **0.747** | 0.010 |
| Path F1 | 0.632 | 0.778 | 0.771 | 0.760 | **0.770** | 0.009 |
| **Exact match** | 7.29% | 51.56% | 53.12% | 51.56% | **52.08%** | 0.90 |
| **Directional accuracy** | **0.708** | 0.703 | 0.703 | 0.688 | **0.698** | 0.009 |
| Hop completeness | 0.574 | 0.733 | 0.725 | 0.722 | **0.727** | 0.006 |

### Depth bands (mean over seeds)

| Band | n | EXP-01 | **EXP-02** | sd | Δ |
|---|---:|---:|---:|---:|---:|
| 1–2 hops | 36 | 77.78% | **91.67%** | 0.00 | +13.89 |
| **3 hops** | 18 | 55.56% | **48.15%** | 6.42 | **−7.41** |
| 4–6 hops | 46 | 42.75% | **73.91%** | 3.77 | **+31.16** |

### Seed agreement (Task A top-1)

| Measure | EXP-01 | **EXP-02** |
|---|---:|---:|
| Unanimous across all 3 seeds | 62 / 100 | **74 / 100** |
| Seeds disagree | 38 | 26 |
| Majority-vote accuracy | 59.00% | 76.00% |
| Of the split cases, at least one seed correct | 25 / 38 | 23 / 26 |

### Faithfulness and efficiency

| Metric | EXP-01 (3 seeds) | seed 42 | seed 43 | seed 44 | **EXP-02 mean** |
|---|---:|---:|---:|---:|---:|
| **Grounding rate** | 0.997 | 1.000 | 1.000 | 1.000 | **1.000** |
| **Invented nodes** | 1.0 | 0 | 0 | 0 | **0** |
| Abstentions | 0 | 0 | 0 | 0 | **0** |
| **Expected calibration error** | 0.269 | 0.118 | 0.100 | 0.130 | **0.116** |
| Prompt tokens | 100,700 | 143,267 | 143,323 | 143,407 | 143,332 |
| Completion tokens | 158,737 | 145,264 | 143,066 | 147,516 | 145,282 |
| Errors | 0 | 0 | 0 | 0 | **0** |

Three seeds cost **865,843 tokens and $0.1630**, about $0.0543 per seed.

**Latency is not reported as a model property.** Per-case means were 17.34 s, 21.91 s and 29.34 s. Seed 44 was completed under a nearly exhausted daily allowance and its figure includes the waits the client spends honouring the provider's stated rate-limit delay (D-016). Use the seed 42 figure of ~17.3 s for any efficiency claim.

---

## 7. Insights

### 7.1 Retrieval contributed nothing to causal ordering

**Directional accuracy: EXP-01 0.708 ± 0.063, EXP-02 0.698 ± 0.009.**

Retrieval lifted label accuracy by 18 points and exact match by 45, yet direction did not move — and if anything it is marginally *lower*. The gap is well inside EXP-01's own seed spread, so the honest statement is that the two conditions are indistinguishable on this metric.

The reading: retrieval helps the model identify *which* cause applies and supplies a chain template to copy, but adds no capacity to reason about *ordering*.

**Directional accuracy is therefore the metric the causal graph exists to move.** If EXP-05 leaves it near 0.70, the graph is contributing retrieval quality rather than causal reasoning. Measured across three seeds rather than one, this target is now firm.

### 7.2 The whole gain is weather, and one class actually gets worse

Summing fixes and breaks against EXP-01 over all three seeds — 300 paired case comparisons:

| Class | fixed | broken | net |
|---|---:|---:|---:|
| **DEMAND_SURGE_WEATHER** | **41** | 2 | **+39** |
| LATE_REPLENISHMENT | 10 | 1 | +9 |
| CHRONIC_UNDERSTOCK | 10 | 5 | +5 |
| DEMAND_SURGE_PROMO | 10 | 5 | +5 |
| **DEMAND_SURGE_UNEXPLAINED** | 11 | **15** | **−4** |
| **Total** | **82** | **28** | **+54** |

**Weather alone accounts for +39 of the +54 net gain.** Its recall goes from 0.091 to 0.682 and its F1 from 0.162 to 0.756 — by far the largest movement anywhere in the study.

The mechanism is exactly what §2 predicted. EXP-01 was shown absolute rainfall with no sense of what is normal for that city, so it almost never committed to weather. Retrieval does not supply `precpt_z` either, but it supplies something equivalent: five comparable cases whose recorded outcome shows what a rainfall figure of this size did elsewhere. The model gets the normalisation empirically instead of numerically.

`DEMAND_SURGE_UNEXPLAINED` moves the other way, breaking 15 cases against 11 fixed. That is not noise — it is the predictable cost of the same mechanism, and §7.3 explains it.

### 7.3 The 3-hop band went backwards, and that is informative

**55.56% → 48.15%**, the only band to fall.

That band is almost entirely `DEMAND_SURGE_UNEXPLAINED`, a **residual** category meaning "sold unusually fast, no external driver found". Establishing it requires ruling every driver *out*.

Retrieval is structurally biased against exactly that inference. Every neighbour returned carries a recorded cause, so the evidence placed in front of the model always suggests some explanation. A method that answers "what do similar cases look like" cannot easily support the conclusion "nothing explains this one" — the retrieval step has already filled the context with explanations.

So retrieval buys large gains on classes with a positive signature and pays for them on the one class defined by absence. Plain accuracy conceals this completely; the per-class table and the fix/break decomposition are what surface it.

### 7.4 Exact match rose 7.29% → 52.08%, and this needs an honest caveat

Retrieved neighbours include their **recorded chains**, so the model can copy a template rather than construct one.

That is legitimate RAG behaviour, not a flaw in the condition. But the gain partly reflects **template copying**, not chain reasoning. The flat directional accuracy in §7.1 is direct evidence for this reading: had the model learned to reason about order, direction would have moved too. It did not.

This must be stated in the thesis. Reporting a 45-point exact-match gain without it would overstate what retrieval achieved.

### 7.5 Deep chains improved by 31 points

The 4–6 hop band went 42.75% → 73.91%, and 1–2 hops went 77.78% → 91.67% with **zero variance across seeds**.

Retrieval helps most where unstructured reasoning failed worst. Neighbours carrying multi-step chains give the model a scaffold it could not build alone — which is also why the gain is largest on the deepest band and why §7.4's caveat matters.

### 7.6 Retrieval made the model more honest and better calibrated

| | EXP-01 | EXP-02 |
|---|---:|---:|
| Invented nodes | 1.0 (2, 1, 0 by seed) | **0 in all three seeds** |
| Grounding rate | 0.997 | **1.000** |
| ECE | 0.269 | **0.116** |

Fabrication went to zero in every seed, and calibration error more than halved.

**This is a clean, reportable finding for RQ3**: grounded retrieval improves not only accuracy but *faithfulness* and *self-assessment*. It is the first direct evidence for the study's central architectural premise. The invented-node result is stronger than EXP-01's, where the count varied 2/1/0 across seeds on a base too small to claim an effect; here it is a flat zero three times over.

### 7.7 `CHRONIC_UNDERSTOCK` is still the absorbing class

Precision 0.411 against recall 0.750 — it is predicted far more often than it occurs. When the model cannot identify a driver it defaults to "this store just runs out often": a plausible but unhelpful fallback, and a specific behaviour the causal graph should correct.

### 7.8 Retrieval stabilises the model without making it deterministic

EXP-02 agrees with itself on 74 of 100 cases across seeds, against EXP-01's 62. Grounding reduces the provider's non-determinism but does not remove it.

One detail is worth stating plainly because it is easy to misread. **Seeds 42 and 43 both score exactly 76.00%, yet they disagree on 19 cases** — seed 42 right on 8 of them, seed 43 right on 8, neither on 3. The errors cancel exactly. An identical headline accuracy therefore does *not* mean identical predictions, and a reader comparing only the headline would wrongly conclude retrieval had made the model deterministic.

acc@1 spans just 1 point across seeds (sd 0.58) against EXP-01's 4 (sd 2.08), so comparisons involving EXP-02 can be made on much finer margins than comparisons involving EXP-01.

---

## 8. Limitations

- **Provider non-determinism persists**, though reduced: 26 of 100 cases differ across seeds despite `temperature: 0.0` and an explicit per-call seed. Three seeds bound it; they do not remove it.
- 100 of 200 gold cases.
- Evaluated against derived labels, not human annotation.
- Neighbours expose reference chains, so exact match is partly template copying (§7.4).
- Similarity is computed over a hand-designed signature. A different signature would retrieve different neighbours; this choice is not tuned and not ablated.
- `top_k = 5` is fixed and not varied.
- Retrieval **breaks** 6–11 cases per seed that EXP-01 answered correctly, concentrated in `DEMAND_SURGE_UNEXPLAINED` (§7.2). The headline gain is net, not free.
- Seed 44 was completed across several resume passes under an exhausted daily allowance. This affects wall-clock latency only — every case came from the same pipeline, prompt, model and config stamp (`9cf9cd75fd9f`), and the merged file carries a single provenance stamp (D-015).

---

## 9. Reproduction

```bash
python -m src.labeling.build_retrieval_pool

# three seeds
for s in 42 43 44; do
  USE_TF=0 KMP_DUPLICATE_LIB_OK=TRUE \
    python -m src.runner.run_sharded --exp exp_02 --seed $s --limit 100 --keys 5
done

# if the daily allowance interrupts a run, finish it case by case
python -m src.runner.resume --exp exp_02 --seed 44 --limit 100

# score, aggregate, test
python -m src.runner.score         --exp exp_02 --seed 42
python -m src.evaluation.aggregate --exp exp_02 --seeds 42,43,44
python -m src.evaluation.compare   --a exp_01 --b exp_02 --seeds 42,43,44
```

The pool embedding is built once and cached to `data/processed/embed_cache_<hash>.npy`, keyed on the model name and the signatures themselves, so it rebuilds automatically if either changes. First build ~6 minutes on CPU; afterwards ~27 s to load.

| Artefact | Path |
|---|---|
| Merged results | `results/raw/exp_02_seed{42,43,44}.parquet` |
| Per-shard checkpoints | `results/raw/exp_02_seed{seed}_shard{1..5}.parquet` |
| Per-seed metrics | `results/metrics/exp_02_seed{42,43,44}.json` |
| Cross-seed aggregate | `results/metrics/exp_02_aggregate.json` |
| Retrieval pool | `data/processed/retrieval_pool.parquet` |

---

## 10. What EXP-02 establishes

| Question | Answer |
|---|---|
| Does retrieval help? | Yes — **+18.00 pp** over EXP-01, significant in all 3 seeds after Holm correction |
| Is the gain uniform? | **No** — weather alone is +39 of the +54 net; `DEMAND_SURGE_UNEXPLAINED` is −4 |
| Does it improve causal ordering? | **No** — directional 0.708 → 0.698, inside the seed spread |
| Does it reduce fabrication? | **Yes** — 0 invented nodes in all three seeds, grounding 1.000 |
| Does it improve calibration? | Yes — ECE 0.269 → 0.116 |
| What does it fail at? | The residual class, which retrieval is structurally biased against (§7.3) |
| Is it reproducible? | More than EXP-01 — 74% seed unanimity vs 62%, acc@1 sd 0.58 vs 2.08 |

**The bar is now 75.67% ± 0.58 acc@1 and 0.754 macro F1. The specific targets for the causal graph are directional accuracy (~0.70 and immovable by retrieval), the 3-hop band (which retrieval made worse), and `CHRONIC_UNDERSTOCK` precision (0.411).**
