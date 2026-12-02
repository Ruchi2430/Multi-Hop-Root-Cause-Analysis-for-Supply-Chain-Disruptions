# EXP-01 — Unstructured Language Model

**Role:** Tests whether structure is needed at all
**Status:** Complete · 100 cases × 3 seeds (42, 43, 44) · 0 errors · $0.1655
**Config:** `config/experiments/exp_01.yaml` · config stamp `9cf9cd75fd9f`
**Model:** `openai/gpt-oss-20b` via Groq, temperature 0.0, seed passed per call
**Headline:** acc@1 **57.67% ± 2.08** against a 20.00% floor

---

## 1. Purpose

EXP-01 gives a language model the raw operational record and nothing else — **no knowledge graph, no retrieval, no worked examples** — and asks it to diagnose the stockout.

It answers: **how far does a language model get on its own?**

This matters because every later condition adds machinery on top of a language model. If the model alone already performs well, the machinery must justify itself against that, not against the trivial floor. EXP-01 sets the bar that structure has to clear.

---

## 2. Design rationale

### What the model is shown

Exactly what a store manager would see in the record, and nothing derived:

- Hour-by-hour sales and stock availability for the 16 trading hours
- Day totals
- Conditions: discount, promotion flag, holiday flag, rainfall, temperature, humidity, wind
- **That store-product's own typical figures** — typical hourly sales, typical worst day
- The previous day's hours without stock

### What the model is deliberately **not** shown

| Withheld | Why |
|---|---|
| `rate_z`, `precpt_z` | These are the labelling rule's inputs. Supplying them would hand over the answer |
| Per-series standard deviation | Without it, `rate_z` cannot be reconstructed by any condition |
| `derived_label`, `stratum`, `hops` | The answer itself |
| Retrieved examples | That is EXP-02 |

This separation is enforced by a unit test that fails if any derived field appears in the rendered evidence.

### Why raw hourly data rather than a summary

The two principles the prompt teaches are only checkable against hourly data:

1. **Timing reveals cause.** A store already empty at opening did not sell out — no trading had occurred.
2. **Judge against that store's own normal, not absolute numbers.** Twelve units is fast for a store that usually sells three and slow for one that usually sells forty.

---

## 3. End-to-end flow

```
  gold_200.parquet  ->  first 100 cases by annotation_order
            |
            v
  split into 5 contiguous shards of 20
  (cases 1-20, 21-40, 41-60, 61-80, 81-100)
            |
     +------+------+------+------+------+
     |      |      |      |      |      |
   key1   key2   key3   key4   key5        <- 5 Groq keys, run in parallel
     |      |      |      |      |
     v      v      v      v      v
  +-----------------------------------------------+
  |  per case:                                    |
  |    render raw evidence (no derived fields)    |
  |    system prompt + vocabulary + JSON schema   |
  |    -> model                                   |
  |    parse JSON (tolerant of fences / prose)    |
  |    check label is in the permitted vocabulary |
  |    check chain nodes are in the vocabulary    |
  |    write row immediately (checkpointed)       |
  +-----------------------------------------------+
     |      |      |      |      |
     +------+------+------+------+
            |
            v
  merge 5 shards -> exp_01_seed{seed}.parquet (100 rows)
            |
            v
  evaluate() -> Task A + Task B + depth bands + fabrication
            |
            v
  repeat for seeds 42, 43, 44
            |
            v
  aggregate -> mean +/- sd, per-class, depth bands, seed agreement
```

**Why sharded.** Groq applies rate limits per key, so five keys give roughly five times the throughput. Each shard checkpoints separately, so a failed shard can be rerun without repeating the others.

---

## 4. Pseudocode

```
FUNCTION render_raw_evidence(case):
    lines <- store id, product id, city, date, trading hours
    FOR hour IN 6..21:
        lines <- append (hour, units sold, in stock yes/no)
    lines <- append day totals
    lines <- append discount, promotion, holiday, rainfall, temperature,
                    humidity, wind
    lines <- append THIS STORE NORMALLY: typical hourly sales,
                    typical worst day
    lines <- append THE DAY BEFORE: hours without stock

    ASSERT no derived field appears anywhere in lines
    RETURN lines


FUNCTION exp01_flat_llm(case, config, seed, context):
    evidence <- render_raw_evidence(case)

    system <- "You are a retail supply chain analyst.
               1. TIMING REVEALS CAUSE.
               2. JUDGE AGAINST THAT STORE'S OWN NORMAL.
               If the evidence supports no single cause, say so."

    user   <- evidence
            + permitted node types and root cause labels
            + required JSON schema

    result <- model.complete(system, user)        # retry with backoff

    IF result failed:
        RETURN row with error recorded, prediction null

    parsed <- extract_json(result.text)           # tolerant of fences/prose

    IF parsed.root_cause NOT IN permitted labels:
        record error "label outside vocabulary"   # a prediction error,
                                                  # not a crash

    RETURN {
        pred_label      : parsed.root_cause,
        pred_ranked     : parsed.ranked_causes,
        pred_chain      : parsed.chain,
        pred_verdict    : parsed.verdict,
        pred_confidence : parsed.confidence,
        narrative       : parsed.narrative,
        prompt_tokens, completion_tokens, latency
    }


FUNCTION run_sharded(experiment, n_cases, n_keys):
    cases  <- first n_cases of gold set by annotation_order
    shards <- split cases into n_keys contiguous blocks
    PARALLEL FOR shard_i, key_i IN zip(shards, keys):
        FOR case IN shard_i:
            row <- pipeline(case) using client bound to key_i
            append row to shard file every 5 cases
    merge shard files -> single result file
    evaluate merged file
```

---

## 5. Implementation notes

**Tolerant JSON extraction.** Open-weight models wrap JSON in prose or code fences more often than frontier models. The parser strips fences, then falls back to brace-matching. A response genuinely containing no object is recorded as an error rather than silently dropped.

**Token budget.** The first smoke test returned 1,158 completion tokens against a 1,500 cap. These models emit reasoning tokens, so a harder case risked truncating mid-JSON. The cap was raised to 3,000 before the run. **This is why the smoke test happens before the real run.**

**Vocabulary violations are predictions, not crashes.** A label outside the permitted set is recorded in the `error` column while the row is still written. That keeps fabrication measurable rather than discarded.

---

## 6. Results

All figures are over **three seeds (42, 43, 44)**, 100 cases each, 0 errors. A single seed is one draw; the reportable figure is the mean with its spread. Per-seed values are given throughout so the variation is visible rather than averaged away.

### Task A — root cause localisation (n = 100)

| Metric | EXP-00 | seed 42 | seed 43 | seed 44 | **EXP-01 mean** | sd | Δ vs EXP-00 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Accuracy at rank 1 | 20.00% | 60.00% | 57.00% | 56.00% | **57.67%** | 2.08 | **+37.67** |
| Accuracy at rank 3 | 47.00% | 91.00% | 86.00% | 89.00% | **88.67%** | 2.52 | +41.67 |
| Macro F1 | 0.056 | 0.572 | 0.552 | 0.544 | **0.556** | 0.014 | +0.500 |

**Paired McNemar, exact (two-sided binomial on discordant pairs):**

| Seed | fixes | breaks | difference | 95% CI | p |
|---|---:|---:|---:|---:|---:|
| 42 | 40 | 0 | +40.00 pp | [+31.00, +50.00] | 1.82e-12 |
| 43 | 37 | 0 | +37.00 pp | [+28.00, +47.00] | 1.46e-11 |
| 44 | 36 | 0 | +36.00 pp | [+27.00, +45.00] | 2.91e-11 |

Holm-adjusted across the three seeds: 5.46e-12, 2.91e-11, 2.91e-11 — **significant in every seed**. The exact test is used rather than the chi-square approximation because the `breaks` cell is zero in all three seeds, where the approximation is unreliable.

**In three independent runs the language model broke not a single case that EXP-00 had right.** The gain is strictly additive.

### Per class (mean over seeds)

| Class | n | Precision | Recall | F1 | F1 sd |
|---|---:|---:|---:|---:|---:|
| LATE_REPLENISHMENT | 13 | 1.000 | 0.718 | **0.835** | 0.030 |
| REPLENISHMENT_FAILURE | 20 | 0.714 | 1.000 | **0.833** | **0.000** |
| DEMAND_SURGE_UNEXPLAINED | 18 | 0.629 | 0.556 | 0.589 | 0.052 |
| DEMAND_SURGE_PROMO | 15 | 0.415 | 0.600 | 0.490 | 0.029 |
| CHRONIC_UNDERSTOCK | 12 | 0.330 | 0.611 | 0.427 | 0.087 |
| **DEMAND_SURGE_WEATHER** | 22 | **0.889** | **0.091** | **0.162** | 0.077 |

### Task B — chain reconstruction (n = 64)

| Metric | EXP-00 | seed 42 | seed 43 | seed 44 | **mean** | sd |
|---|---:|---:|---:|---:|---:|---:|
| Path precision | 0.380 | 0.695 | 0.697 | 0.669 | **0.687** | 0.016 |
| Path recall | 0.285 | 0.632 | 0.605 | 0.596 | **0.611** | 0.018 |
| Path F1 | 0.321 | 0.645 | 0.633 | 0.619 | **0.632** | 0.013 |
| Exact match | 0.000 | 6.25% | 6.25% | 9.38% | **7.29%** | 1.80 |
| **Directional accuracy** | **0.000** | 0.719 | 0.766 | 0.641 | **0.708** | 0.063 |
| Hop completeness | 0.056 | 0.623 | 0.553 | 0.545 | **0.574** | 0.043 |

### Depth bands (mean over seeds)

| Band | n | EXP-00 | **EXP-01** | sd |
|---|---:|---:|---:|---:|
| 1–2 hops | 36 | 36.11% | **77.78%** | 4.81 |
| 3 hops | 18 | 0.00% | 55.56% | 5.56 |
| 4–6 hops | 46 | 15.22% | **42.75%** | 3.32 |

### Seed agreement (Task A top-1)

| Measure | Value |
|---|---:|
| Unanimous across all 3 seeds | **62 / 100** |
| Seeds disagree | **38** |
| Majority-vote accuracy | 59.00% |
| Of the 38 split cases, at least one seed correct | 25 |

### Faithfulness and efficiency

| Metric | seed 42 | seed 43 | seed 44 | **mean** |
|---|---:|---:|---:|---:|
| **Grounding rate** | 0.994 | 0.997 | 1.000 | **0.997** |
| **Invented nodes** | 2 | 1 | 0 | **1.0** |
| Abstentions | 0 | 0 | 0 | **0** |
| **Expected calibration error** | 0.230 | 0.274 | 0.302 | **0.269** |
| Prompt tokens | 100,700 | 100,700 | 100,700 | 100,700 |
| Completion tokens | 155,911 | 158,351 | 161,949 | 158,737 |
| Errors | 0 | 0 | 0 | **0** |

Three seeds cost **778,311 tokens and $0.1655** in total, $0.0552 per seed.

**Latency is not reported as a model property.** Mean per-case latency was 19.78 s and 19.63 s for seeds 42 and 43, but 31.99 s for seed 44. Seed 44 was completed under a nearly exhausted daily allowance, so its figure includes the waits the client spends honouring the provider's stated rate-limit delay (D-016). The number measures the free tier, not the model, and efficiency claims should use the seed 42–43 figure of roughly 19.7 s.

---

## 7. Insights

### 7.1 A language model alone is a strong baseline, not a strawman

**57.67% ± 2.08 against a 20.00% floor**, macro F1 0.056 → 0.556, and across three seeds **not one case broken** relative to EXP-00. Every later condition must beat this, which makes the study more demanding and the eventual claims more credible.

### 7.2 The provider is not deterministic, and the size of that matters

`temperature` is 0.0 and the seed is passed to the API on every call, so a sceptical reader expects the three runs to be identical. They are not: **the seeds agree on only 62 of 100 cases.**

This is the single most important methodological finding in EXP-01, because it sets a noise floor for the whole study:

- acc@1 ranges 56.00–60.00% across seeds, a **4-point spread** from nothing but provider non-determinism.
- Any single-seed comparison smaller than roughly 4 points is inside that noise and cannot be claimed.
- Majority voting over the three seeds gives 59.00%, which is *below* the best single seed. The variation does not cancel into a better answer — it is churn, not an ensemble.

Where the disagreement sits is more informative than its size. Comparing seeds 42 and 43, 28 cases flip, and they are concentrated almost entirely in the demand-surge family:

| True label | Cases that flip | Share of class |
|---|---:|---:|
| DEMAND_SURGE_UNEXPLAINED | 10 / 18 | 56% |
| DEMAND_SURGE_WEATHER | 8 / 22 | 36% |
| DEMAND_SURGE_PROMO | 5 / 15 | 33% |
| LATE_REPLENISHMENT | 3 / 13 | 23% |
| CHRONIC_UNDERSTOCK | 2 / 12 | 17% |
| **REPLENISHMENT_FAILURE** | **0 / 20** | **0%** |

`REPLENISHMENT_FAILURE` never flips — and it is also the class with F1 sd of exactly 0.000 across all three seeds. Where the evidence is unambiguous ("opened with no stock, therefore the delivery failed"), the model is perfectly stable. Where it must discriminate between competing drivers of the same surge, it is unstable. **Instability tracks genuine ambiguity in the evidence, not random noise across the board.**

On 13 of the 28 flipped cases neither seed is correct, so most of the churn is between wrong answers rather than a coin flip between right and wrong.

### 7.3 Directional accuracy 0.000 → 0.708 is the cleanest signal

This metric cannot be gamed by shared terminal nodes. The model is genuinely recovering **causal ordering** — it knows rain precedes demand surge precedes depletion.

But exact match is only 7.29%. It gets the *order* right far more often than the *complete chain*. It knows the direction of causation without reliably assembling all the steps.

### 7.4 Accuracy collapses as chains deepen

77.78% → 55.56% → 42.75%. A **35-point drop** from shallow to deep, and the pattern holds in every seed individually.

Unstructured reasoning handles shallow attribution well — "opened empty, therefore delivery failed" is a one-step inference visible directly in the record. Deep chains require holding several linked inferences together, and that is where it fails.

**This is precisely the gap a causal graph is supposed to close**, and it is now a measured quantity rather than an assumption.

### 7.5 The weather failure is the most informative single number

`DEMAND_SURGE_WEATHER`: **precision 0.889, recall 0.091.** It misses 20 of 22 cases on average.

The model only claims weather when it is nearly certain, and is usually right when it does. But it almost never commits. It is being shown absolute rainfall (`precpt = 3.2`) with no indication of what is normal **for that city**, so it cannot tell an unusual day from an ordinary one.

That is a direct consequence of the design choice in §2 — withholding `precpt_z`. The finding is therefore not a defect but a measurement of how much that normalisation is worth.

Plain accuracy would have concealed this completely. Macro F1 and the per-class table are what surface it.

### 7.6 Fabrication is rare, and varies by seed

**Mean 1.0 invented nodes, grounding 0.997.** Per seed: 2, 1, 0.

> **Correction.** This originally read 10 invented nodes at grounding 0.969. Nine of those were `HolidayEvent`, a declared node type listed in the prompt's own permitted vocabulary, which the metric was wrongly counting as invented because `VOCAB` had been derived from the reference chains rather than from the ontology. The error was found while evaluating EXP-05 and is documented in that report, §9. All runs were re-evaluated from stored predictions.
>
> The corrected claim is weaker than the original and is stated as such: **adding a language model introduced fabrication about once in 100 cases**, not ten times.

The genuine cases are instructive. The model emitted `CHRONIC_UNDERSTOCK` — a *root-cause label* — as a step in a causal chain. It confused the two vocabularies it was given rather than inventing a concept outright.

EXP-00 scored 1.000 by construction, so any non-zero value here is attributable to the generative component. One occurrence in 100 is a low rate. Note that seed 44 produced **zero** invented nodes, so even this small effect is not stable across seeds and should not be over-read.

### 7.7 Badly overconfident

**ECE 0.269 ± 0.036** — the model states high confidence while being right 58% of the time. Confidence is close to useless as a filter here, which matters for any deployment relying on it to triage cases for human review. The error grows monotonically across seeds as accuracy falls (0.230 at 60.00%, 0.302 at 56.00%), which is what an uncalibrated model does: confidence stays put while correctness moves.

---

## 8. Limitations

- **Provider non-determinism, now quantified.** Despite `temperature: 0.0` and an explicit per-call seed, the three runs agree on only 62 of 100 cases and acc@1 spans 4 points. Three seeds bound this but do not remove it; any claimed improvement under 4 points is inside the noise.
- 100 of 200 gold cases.
- Evaluated against **derived labels**, not human annotation. The ceiling any method faces is unknown until the gold set is annotated.
- `openai/gpt-oss-20b` is a small open-weight model. A capability ceiling cannot be ruled out as a partial explanation of the deep-chain collapse; ABL-08 exists to test this.
- Seed 44 was completed across several resume passes under an exhausted daily token allowance. This affects wall-clock latency only — every case was produced by the same pipeline, prompt, model and config stamp (`9cf9cd75fd9f`), and the merged file is verified to carry a single provenance stamp (D-015).

---

## 9. Reproduction

```bash
# .env must contain GROQ_API_KEY_1 .. GROQ_API_KEY_5
for s in 42 43 44; do
  python -m src.runner.run_sharded --exp exp_01 --seed $s --limit 100 --keys 5
done

# if a run is interrupted by the daily allowance, finish it case by case:
python -m src.runner.resume --exp exp_01 --seed 44 --limit 100 --per-case 3500

# score, aggregate, and test
python -m src.runner.score      --exp exp_01 --seed 42
python -m src.evaluation.aggregate --exp exp_01 --seeds 42,43,44
python -m src.evaluation.compare   --a exp_00 --b exp_01 --seeds 42,43,44
```

Roughly 7 minutes wall clock per seed across 5 shards on a fresh allowance. 300 calls total, 778,311 tokens, $0.1655.

| Artefact | Path |
|---|---|
| Merged results | `results/raw/exp_01_seed{42,43,44}.parquet` |
| Per-shard checkpoints | `results/raw/exp_01_seed{seed}_shard{1..5}.parquet` |
| Per-seed metrics | `results/metrics/exp_01_seed{42,43,44}.json` |
| Cross-seed aggregate | `results/metrics/exp_01_aggregate.json` |

`score.py` refuses to score a run with fewer than 100 usable cases, and `aggregate.py` refuses to average seeds covering different case sets. Both guards exist because a partial run merges into a file that looks complete.

---

## 10. What EXP-01 establishes for later conditions

| Question | Answer |
|---|---|
| Does a language model beat the floor? | Yes, decisively — +37.67 pp mean, p < 3e-11 in all 3 seeds after Holm correction |
| Does it ever break what EXP-00 got right? | No — 0 breaks in all three seeds |
| Does it recover causal ordering? | Partly — directional 0.708, exact match 7.29% |
| Where does it fail? | Deep chains (−35 points) and weather attribution (recall 0.091) |
| Does it fabricate? | Rarely — 1.0 invented nodes on average, and 0 in seed 44 |
| Is its confidence usable? | No — ECE 0.269 |
| Is it reproducible? | **Not exactly** — 62% seed unanimity, 4-point acc@1 spread at temperature 0.0 |

**The bar for every later condition is 57.67% ± 2.08 acc@1 and 0.556 macro F1 — and any improvement smaller than about 4 points is inside the seed noise and cannot be claimed on a single seed.**
