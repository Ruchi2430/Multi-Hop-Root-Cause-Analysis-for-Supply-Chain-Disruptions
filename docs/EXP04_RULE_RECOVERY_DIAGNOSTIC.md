# EXP-04 — Rule-Recovery Diagnostic

> ## ⚠ NOT A BASELINE
>
> EXP-04 scores 100.00%. This is a **tautology, not a result**, and it must
> never appear in a comparison table alongside EXP-00 to EXP-03.
>
> It is included because the property it demonstrates — that the derived
> labels are a deterministic function of six quantities — has to be stated
> openly for every other condition to be read correctly, and because it
> constrains how EXP-05 may be built.

**Role:** Establishes a property of the benchmark
**Status:** Complete · 100 cases · deterministic · no API calls
**Config:** `config/experiments/exp_04.yaml`
**Estimator:** conditional lift, **binned at the labelling rule's own thresholds**

---

## 1. Purpose

EXP-04 answers a question about the benchmark rather than about any method:

**How much of the ground truth is determined by the quantities the labelling rule reads?**

The answer is: all of it. Given those six quantities at those thresholds, the label — and therefore the chain — is fixed. Establishing this explicitly is what allows the other conditions to be interpreted honestly.

---

## 2. How this was discovered

EXP-03 was originally written with hand-chosen feature bins. It scored **100.00%** on the first run, and 100% is a failure signal rather than a success.

The cause, on inspection, was that the feature set *was* the labelling rule's input, discretised at the rule's own thresholds:

| Feature as written | Rule input it encodes | Threshold |
|---|---|---|
| `onset` bucket | `opens empty` | hour 6 |
| `restock` | `midday_restock` | — |
| `rate_z` bucket | `surge` | **1.0** |
| `weather` bucket | `wet` | **1.0** |
| `promo` | `promo` | — |
| `chronic` bucket | `chronic` | **0.3** |

The estimator had not learned anything. It had decoded a function it was handed.

Rather than delete it, the two versions were separated: **EXP-03** learns its boundaries from data and is the baseline; **EXP-04** keeps the rule's boundaries and is this diagnostic.

---

## 3. The difference from EXP-03, precisely

Same estimator, same training pool, same code path. **Only the binning differs.**

| | EXP-03 (baseline) | **EXP-04 (diagnostic)** |
|---|---|---|
| Boundaries | Learned from training quantiles | **Copied from the labelling rule** |
| Deviation feature | `rate_ratio` = pre-onset rate ÷ own typical rate | **`rate_z`**, the rule's exact quantity |
| Cut points | `[0.0, 1.43, 2.35]` | **`[0, 1, 2]`** — the rule's `surge > 1.0` |
| Chronic cut | `[0.43, 0.57, 0.71]` | **`[0.3]`** — the rule's threshold |
| Can reconstruct the rule? | **No** — σ is supplied to no condition | **Yes, exactly** |

### A worked example — two real cases either side of the boundary

| Case | `rate_z` | True label | EXP-04 sees | EXP-03 sees |
|---|---:|---|---|---|
| `S648_P136_20240612` | 0.963 | CHRONIC_UNDERSTOCK | `< 1.0` → **surge = False** | ratio 1.54 → **bin q2** |
| `S207_P194_20240518` | 1.060 | DEMAND_SURGE_UNEXPLAINED | `> 1.0` → **surge = True** | ratio 1.80 → **bin q2** |

**EXP-04 separates them perfectly** — it is applying the rule's own test.
**EXP-03 places them in the same bin** and cannot tell them apart, because it was never given `rate_z` and cannot compute it.

### Determinism, measured on all 20,001 pool cases

| | Distinct profiles | Map to exactly one label | Cases ambiguous |
|---|---:|---:|---:|
| **EXP-04** | **239** | **100.00%** | **0.00%** |
| EXP-03 | 6,334 | 87.05% | 17.79% |

Zero ambiguity. Every feature combination fixes one label. That is decoding, not learning.

---

## 4. End-to-end flow

```
  retrieval_pool.parquet (20,001)
            |
            v
  bin features AT THE RULE'S OWN THRESHOLDS
    onset      : opening | morning | midday | evening   (split at 6)
    rate_z     : below | normal | elevated | high       (split at 1.0)
    precpt_z   : below | normal | elevated | high       (split at 1.0)
    oos_freq_7d: infrequent | frequent                  (split at 0.3)
    restock    : yes | no
    promo      : yes | no
            |
            v
  fit conditional lift  ->  239 profiles, all deterministic
            |
            v
  for each of the 100 evaluation cases:
      bin identically -> look up -> argmax
            |
            v
  100.00% accuracy                     <-- tautology, by construction
            |
            v
  exp_04_seed42.parquet   (retained as a diagnostic record)
```

---

## 5. Pseudocode

```
FUNCTION rule_bins(case):
    # Deliberately mirrors the labelling rule in config/thresholds.yaml
    RETURN {
        onset   : "opening"  IF onset <= 6
                  ELSE "morning" IF onset <= 11
                  ELSE "midday"  IF onset <= 15
                  ELSE "evening",

        rate_z  : bucket(rate_z,   cuts = [0, 1, 2]),   # rule: surge > 1.0
        weather : bucket(precpt_z, cuts = [0, 1, 2]),   # rule: wet   > 1.0
        chronic : "frequent" IF oos_freq_7d > 0.3       # rule threshold
                  ELSE "infrequent",
        restock : yes/no,
        promo   : yes/no
    }


FUNCTION determinism(pool, binning):
    profiles <- group pool cases by their full feature profile
    FOR each profile:
        n_labels <- count of distinct labels within that profile
    RETURN {
        share_deterministic : fraction of profiles with n_labels == 1,
        cases_ambiguous     : cases sitting on a profile with n_labels > 1
    }

# EXP-04: share_deterministic = 1.00, cases_ambiguous = 0
# EXP-03: share_deterministic = 0.87, cases_ambiguous = 3,558 (17.79%)
```

The prediction path is identical to EXP-03. Only `rule_bins` replaces quantile binning.

---

## 6. Results

### Task A — as expected, and meaningless as a comparison

| Metric | Value |
|---|---:|
| Accuracy at rank 1 | **100.00%** |
| Accuracy at rank 3 | 100.00% |
| Macro F1 | **1.000** |
| Expected calibration error | 0.001 |

Every class: precision 1.000, recall 1.000, F1 1.000. Every depth band: 100.00%.

### Task B — where even perfect labelling stops helping

| Metric | Value |
|---|---:|
| Path precision | 0.984 |
| Path recall | 0.518 |
| Path F1 | 0.673 |
| **Exact match** | **0.000** |
| Directional accuracy | 0.969 |
| **Hop completeness** | **0.050** |

---

## 7. Insights

### 7.1 The benchmark's ground truth is a closed function

The chain is determined by the label; the label is determined by six quantities. Therefore **the entire ground truth, Task A and Task B alike, is determined by those six quantities.**

This is not a flaw so much as a fact that must be stated. It has three consequences.

### 7.2 It explains why EXP-01 and EXP-02 fall short of 100%

Those conditions see **raw hourly evidence** and must infer the deviations themselves. That inference is the genuinely hard part, and it is what they were actually measuring:

| Condition | Given | acc@1 |
|---|---|---:|
| EXP-01 | Raw record only | 57.67% |
| EXP-02 | Raw record + 5 similar cases | 75.67% |
| EXP-03 | Derived quantities, own boundaries | 91.00% |
| **EXP-04** | **Derived quantities at the rule's boundaries** | **100.00%** |

Read as a sequence this is informative: it measures **how much of the task is inference from raw data** versus attribution given the right quantities. Roughly 44 points of the gap is inference difficulty; the final 9 points is knowing exactly where the boundary sits.

### 7.3 It constrains how EXP-05 may be built — the most important consequence

The proposed framework's graph nodes (`DemandRateSurge`, `PrecipitationAnomaly`) encode exactly these quantities. **If the graph hands the model pre-computed event nodes derived at the rule's thresholds, EXP-05 will also score ~100% on Task A for the same hollow reason.**

That would produce an impressive and meaningless number. Three options follow, and one must be chosen before the graph is built:

| Option | Consequence |
|---|---|
| Graph nodes carry derived quantities | Task A becomes tautological; only Task B and faithfulness carry meaning |
| Graph retrieval driven only by raw evidence | Task A stays meaningful; harder to build |
| Evaluate against **human gold labels** | The tautology dissolves — see §7.4 |

### 7.4 The resolution already exists in the study design

Every current Task A number is measured against `derived_label` — the rule's own output. A method holding the rule's inputs scores 100% against it **by definition**.

But the 200 gold cases are to be **independently annotated by humans**. Against those labels the rule will not score 100%. Silver–gold agreement is exactly the ceiling the design set out to measure, and it is what makes the benchmark non-trivial.

| | Currently | After annotation |
|---|---|---|
| Ground truth | Rule output | **Human gold labels** |
| What rule-input methods score | 100% (tautology) | Silver–gold agreement, whatever it proves to be |
| Status of results so far | Provisional | Valid, but against silver only |

**This makes the annotation the binding constraint on interpreting every Task A number in the study**, and argues for promoting it above its scheduled position.

### 7.5 Even perfect attribution does not produce a chain

EXP-04 knows the label with certainty and still records **exact match 0.000 and hop completeness 0.050**, because it emits a two-node chain.

Knowing *what* caused a stockout does not tell you *how it propagated*. That separation is the clearest argument that Task B is the substantive task — and it holds even for a method that cannot get the label wrong.

### 7.6 Directional accuracy 0.969 confirms the metric warning

The highest directional accuracy of any condition, produced by the shortest chains and the lowest hop completeness. Together with EXP-03's 0.875, this closes the case: **directional accuracy must always be reported alongside hop completeness**, or short-chain methods will appear to reason about ordering better than methods that actually do.

---

## 8. Why this is reported rather than deleted

Three reasons:

1. **Suppressing it would hide a property of the benchmark** that an examiner should know and would likely find.
2. **It explains the EXP-01 → EXP-04 progression**, which is itself an informative decomposition of the task.
3. **It changes how EXP-05 must be designed.** Discovering this after building the graph would have meant discarding a headline result.

It was found because a 100% score was treated as a failure signal rather than a success. That instinct is worth recording in the thesis.

---

## 9. Handling rules

| Rule | |
|---|---|
| ❌ Never | Report in a comparison table with EXP-00 to EXP-03 |
| ❌ Never | Cite 100.00% as method performance |
| ✅ Always | Label as a diagnostic wherever it appears |
| ✅ Always | Cite alongside the determinism figures (239 profiles, 100% deterministic) |
| ✅ Always | Reference when justifying EXP-05's graph design |

The config header and the experiment name both carry "NOT a baseline" so the constraint travels with the artefact.

---

## 10. Reproduction

```bash
python -m src.runner.run --exp exp_04 --limit 100
```

Deterministic, no API key. To reproduce the determinism comparison:

```bash
python -c "
import pandas as pd
from src.graph.lift import LiftModel
pool = pd.read_parquet('data/processed/retrieval_pool.parquet')
for mode in ['rule','quantile']:
    print(mode, LiftModel(mode=mode).fit(pool).determinism(pool))
"
```

| Artefact | Path |
|---|---|
| Results | `results/raw/exp_04_seed42.parquet` |
| Metrics | `results/metrics/exp_04_seed42.json` |
| Both binning modes | `src/graph/lift.py` |

---

## 11. What EXP-04 establishes

| Question | Answer |
|---|---|
| Are the derived labels deterministic? | **Yes — 239 profiles, 100% map to one label** |
| Does that make the benchmark invalid? | **No** — provided conditions are evaluated from raw evidence, and provided human labels become the ground truth |
| Does it constrain EXP-05? | **Yes** — the graph must not hand the model the rule's quantities, or its Task A number is hollow |
| Does perfect attribution solve Task B? | **No** — exact match 0.000 even at 100% label accuracy |
| Is directional accuracy trustworthy alone? | **No** — 0.969 here, from the weakest chains in the study |
