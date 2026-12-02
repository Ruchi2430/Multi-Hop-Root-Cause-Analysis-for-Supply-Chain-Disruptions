# EXP-03 — Statistical Association Only

**Role:** Tests whether generative reasoning is needed at all
**Status:** Complete · 100 cases · deterministic · no API calls
**Config:** `config/experiments/exp_03.yaml`
**Estimator:** conditional lift, quantile binning learned from training data

---

## 1. Purpose

EXP-03 removes the language model entirely and asks: **can plain statistical association do this job?**

It is the mirror image of EXP-01 and EXP-02, which removed structure but kept generation. Together the three isolate where the value actually lies. If statistics alone matches or beats a language model, the generative component must justify itself on something other than accuracy.

---

## 2. Design rationale

### The estimator

Conditional lift — the same machinery that weights edges in the causal graph, applied directly to attribution rather than to path construction:

```
lift(c | f = v) = P(c | f = v) / P(c)
```

A lift above 1 means that feature value is more common among cases of class `c` than among cases generally. Evidence is combined under conditional independence:

```
score(c) = P(c) · Π_f lift(c | f = v_f)
```

**The independence assumption is not defensible in general** — onset hour and pre-onset selling rate are plainly related. It is stated rather than concealed. EXP-03 exists to establish what association alone achieves, not to be a strong classifier.

### Fairness: the same information as EXP-01

The estimator receives exactly what EXP-01 saw, processed statistically rather than generatively:

| Given | Withheld |
|---|---|
| onset hour, stockout duration | `rate_z`, `precpt_z` — the rule's own quantities |
| pre-onset selling rate | per-series standard deviation |
| **the store's own typical rate** | the labelling rule's thresholds |
| rainfall, promotion, day of week | |
| prior-7-day stockout frequency | |

The closest it can get to a deviation measure is `rate_ratio = pre_rate ÷ own_mean_rate`. Without the standard deviation it **cannot reconstruct `rate_z`**, which is what the labelling rule actually tests.

### Boundaries learned, not supplied

This is the decisive design choice. Continuous features are cut at **quantiles learned from the training pool**:

| Feature | Learned cut points |
|---|---|
| onset | 6.0, 9.0, 11.0 |
| oos_hours | 11.0, 12.0, 16.0 |
| pre_rate | 0.0, 0.075, 0.133 |
| **rate_ratio** | **0.0, 1.43, 2.348** |
| precpt | 1.528, 2.373, 4.484 |
| oos_freq_7d | 0.429, 0.571, 0.714 |

None coincides with a rule threshold. The rule tests `rate_z > 1.0`; the estimator's nearest boundary is `rate_ratio > 1.43`, a different quantity cut in a different place.

**Consequence, measured on the pool:**

| | Distinct profiles | Deterministic | Cases ambiguous |
|---|---:|---:|---:|
| EXP-03 (quantile) | 6,334 | 87.05% | **17.79%** |
| EXP-04 (rule bins) | 239 | 100.00% | 0.00% |

EXP-03 leaves nearly a fifth of cases genuinely undecidable from its features. Its accuracy is earned against real ambiguity. *(EXP-04 documents the contrast — see its own report.)*

### A single-hop method, stated as such

The estimator names a cause and asserts a direct link to the symptom. It does not reconstruct intermediate steps, so its chain is deliberately **two nodes long**. That is what a single-hop method actually claims.

---

## 3. End-to-end flow

```
  retrieval_pool.parquet (20,001, gold excluded)
            |
            +--> learn quantile cut points per continuous feature
            |
            +--> P(c) priors per class
            |
            +--> for each feature value v:
            |        lift(c | f=v) = P(c | f=v) / P(c)
            |        with Laplace smoothing
            v
  +-------------------------------------------------------+
  |  for each of the 100 evaluation cases:                |
  |                                                        |
  |    derive continuous features from the record          |
  |      rate_ratio = pre_rate / own_mean_rate             |
  |            |                                           |
  |            v                                           |
  |    bin each using the LEARNED cut points               |
  |            |                                           |
  |            v                                           |
  |    score(c) = log P(c) + sum_f log lift(c | f=v)       |
  |            |                                           |
  |            v                                           |
  |    softmax -> posterior; rank classes                  |
  |            |                                           |
  |            v                                           |
  |    chain = [root node of top class, ExtendedStockout]  |
  |    near_tie if top1 - top2 posterior < 0.10            |
  +-------------------------------------------------------+
            |
            v
  exp_03_seed42.parquet -> evaluate()
```

---

## 4. Pseudocode

```
FUNCTION fit(pool, mode = "quantile", bins = 4, alpha = 1.0):
    # --- learn boundaries from training data only ---
    IF mode == "quantile":
        FOR feature IN continuous_features:
            values     <- derive(feature) FOR each pool case
            edges[f]   <- quantiles of values at 25%, 50%, 75%

    # --- class priors, Laplace smoothed ---
    FOR c IN classes:
        prior[c] <- (count(c) + alpha) / (N + alpha * n_classes)

    # --- per feature-value lift tables ---
    FOR feature IN all_features:
        FOR value IN distinct bins of feature:
            group <- pool cases where bin(feature) == value
            FOR c IN classes:
                p_given <- (count(c IN group) + alpha)
                           / (|group| + alpha * n_classes)
                lift[feature][value][c] <- p_given / prior[c]

    RETURN model


FUNCTION score(case, model):
    f <- bin each feature of `case` using model.edges

    FOR c IN classes:
        # log space: products become sums, avoids underflow
        s[c] <- log(prior[c])
        FOR feature, value IN f:
            IF lift table exists for (feature, value):
                s[c] <- s[c] + log(lift[feature][value][c])

    RETURN softmax(s)          # normalised posterior over classes


FUNCTION exp03_statistical(case, config, seed, context):
    posterior <- score(case, context.lift_model)
    ranked    <- classes sorted by posterior descending
    label     <- ranked[0]

    RETURN {
        pred_label      : label,
        pred_ranked     : ranked[0:3],
        pred_chain      : [ROOT_NODE[label], "ExtendedStockout"],   # 1 hop
        pred_verdict    : "diagnosis",
        pred_confidence : posterior[label],
        near_tie        : posterior[ranked[0]] - posterior[ranked[1]] < 0.10,
        narrative       : "Highest conditional lift favours {label}
                           (posterior {p})."
    }
```

---

## 5. Implementation notes

**Log-space accumulation.** Multiplying six lift values underflows quickly. Scores accumulate as sums of logs and are exponentiated once, with the maximum subtracted for numerical stability.

**Laplace smoothing (α = 1).** Prevents a single unobserved feature-value/class combination from zeroing an entire class.

**A name-mangling bug.** Storing the label column as `__label` inside the class caused `grp.__label` to be rewritten by Python as `grp._LiftModel__label`, raising `AttributeError`. Any attribute beginning with two underscores inside a class body is mangled. Renamed to `label` with bracket access.

**Fitted on the pool, never on the evaluation set.** The pool excludes all 200 gold cases by construction, so leakage discipline holds without further checks.

---

## 6. Results

### Task A — root cause localisation (n = 100)

| Metric | EXP-00 | EXP-01 | EXP-02 | **EXP-03** |
|---|---:|---:|---:|---:|
| Accuracy at rank 1 | 20.00% | 57.67% | 75.67% | **91.00%** |
| Accuracy at rank 3 | 47.00% | 91.00% | 97.00% | **100.00%** |
| Macro F1 | 0.056 | 0.556 | 0.754 | **0.906** |

**Paired McNemar vs EXP-02: fixes 16, breaks 4, p = 1.18e-02 — significant.**
**Paired McNemar vs EXP-01: fixes 39, breaks 4, p = 3.11e-08.**

### Per class

| Class | n | Precision | Recall | F1 | vs EXP-02 |
|---|---:|---:|---:|---:|---:|
| REPLENISHMENT_FAILURE | 20 | 1.000 | 1.000 | 1.000 | 0.000 |
| LATE_REPLENISHMENT | 13 | 1.000 | 1.000 | **1.000** | +0.040 |
| **DEMAND_SURGE_UNEXPLAINED** | 18 | 0.941 | 0.889 | **0.914** | **+0.299** |
| DEMAND_SURGE_PROMO | 15 | 0.824 | 0.933 | 0.875 | +0.064 |
| DEMAND_SURGE_WEATHER | 22 | 0.864 | 0.864 | 0.864 | +0.053 |
| **CHRONIC_UNDERSTOCK** | 12 | **0.818** | 0.750 | **0.783** | **+0.269** |

### Task B — chain reconstruction (n = 64)

| Metric | EXP-02 | **EXP-03** |
|---|---:|---:|
| Path precision | 0.824 | 0.938 |
| Path recall | 0.759 | 0.492 |
| Path F1 | 0.770 | 0.640 |
| **Exact match** | 52.08% | **0.00%** |
| Directional accuracy | 0.698 | 0.875 |
| **Hop completeness** | 0.727 | **0.050** |

### Depth bands

| Band | n | EXP-02 | **EXP-03** | Δ |
|---|---:|---:|---:|---:|
| 1–2 hops | 36 | 88.89% | **91.67%** | +2.78 |
| **3 hops** | 18 | 44.44% | **88.89%** | **+44.44** |
| 4–6 hops | 46 | 84.78% | **91.30%** | +6.52 |

### Faithfulness and efficiency

| Metric | Value |
|---|---:|
| Grounding rate | 1.000 |
| Invented nodes | 0 |
| Expected calibration error | 0.094 |
| Mean latency | ~0 s |
| Tokens | 0 |
| Cost | Nil |

---

## 7. Insights

### 7.1 Statistics beats the language model at naming the cause

**91.00% against 75.67%, +15.00 pp, McNemar exact p = 0.0026.** No model, no cost, microseconds per case.

This is the most consequential result so far, and it directly reframes the study. The question was *"does generative reasoning add value?"* — and for **root-cause attribution the answer is no**.

### 7.2 But it cannot build a chain at all

| | Exact match | Hop completeness |
|---|---:|---:|
| EXP-02 | 52.08% | 0.727 |
| EXP-03 | **0.000** | **0.050** |

So the value splits cleanly, and both halves are defensible findings:

| Task | Winner |
|---|---|
| **Naming the root cause** | Statistics — no language model required |
| **Reconstructing the chain** | Generation — statistics scores essentially zero |

This is a far more interesting result than a single-condition win, and it sets a much harder target for EXP-05: **beat 91.00% on Task A while retaining chain construction.**

### 7.3 The metric trap, now measured

EXP-03 records **directional accuracy 0.875 — higher than EXP-02's 0.698** — while being strictly worse at chains.

| | Mean predicted chain length | Directional | Hop completeness |
|---|---:|---:|---:|
| EXP-02 | 3.26 nodes | 0.698 | **0.727** |
| EXP-03 | **2.00 nodes** | **0.875** | **0.050** |

A two-node chain contains exactly one ordered pair, so directional accuracy is nearly free. **Directional accuracy alone is gameable by predicting short chains.** Hop completeness exposes it — 0.050 against 0.727.

This is a methodological contribution to the evaluation chapter, now demonstrated with numbers rather than asserted.

### 7.4 It solves the class both language-model conditions failed

`DEMAND_SURGE_UNEXPLAINED`: recall 0.444 in EXP-01 **and** EXP-02, unchanged by retrieval. EXP-03 reaches **0.889** — double.

Correspondingly the 3-hop band, which is entirely that class, jumps from 44.44% to 88.89%.

The reason is instructive. That class requires judging whether selling was unusual **for that store**. The statistical model computes `rate_ratio` explicitly and has learned where the informative boundary lies from 20,001 examples. The language model was shown the same two numbers in prose and had to form the comparison itself — and largely failed to.

**The lesson is not that language models cannot compare numbers. It is that an explicit, fitted numeric comparison beats an implicit one done in text.**

### 7.5 `CHRONIC_UNDERSTOCK` precision more than doubled

0.391 → 0.818. In EXP-02 this class absorbed 14 of 21 errors — the model's fallback when it could not identify a driver. The statistical estimator has an explicit `oos_freq_7d` feature with learned boundaries and does not need a fallback.

### 7.6 Perfect grounding, zero cost

No generative component, so no fabrication is possible, and the chain is drawn from the declared vocabulary by construction. Combined with near-zero latency and nil cost, EXP-03 is by a wide margin the most *efficient* condition — which matters for the deployment discussion regardless of what EXP-05 achieves.

---

## 8. Limitations

- **Conditional independence is violated.** Onset hour and selling rate are related; the estimator assumes otherwise. It is a baseline, not a proposed method.
- **Single-hop by construction.** Task B scores must be read as such; it is not attempting chain reconstruction.
- **No explanation.** It outputs a label and a posterior, nothing a planner could act on beyond the label itself.
- **Evaluated against derived labels.** 91.00% is measured against rule output, not human judgement. How much of the remaining 9% is genuine difficulty versus rule noise is unknown until annotation.
- Quantile binning at 4 bins is fixed and not ablated.

---

## 9. Reproduction

```bash
python -m src.labeling.build_retrieval_pool     # must include deviation features
python -m src.runner.run --exp exp_03 --limit 100
```

Deterministic, no API key. Runtime a few seconds, dominated by fitting the lift tables.

| Artefact | Path |
|---|---|
| Results | `results/raw/exp_03_seed42.parquet` |
| Metrics | `results/metrics/exp_03_seed42.json` |
| Estimator | `src/graph/lift.py` |

---

## 10. What EXP-03 establishes

| Question | Answer |
|---|---|
| Does statistics beat a language model at attribution? | **Yes — 91.00% vs 75.67%, p = 0.0026** |
| Does it build chains? | **No — exact match 0.000, hop completeness 0.050** |
| Does it solve what retrieval could not? | Yes — `DEMAND_SURGE_UNEXPLAINED` recall 0.444 → 0.889 |
| Can directional accuracy be trusted alone? | **No — 0.875 from two-node chains** |
| What does it cost? | Nothing |

**EXP-05 must now beat 91.00% on Task A while retaining the chain construction that only generative conditions provide. That is a substantially harder and more meaningful target than beating 75.67%.**
