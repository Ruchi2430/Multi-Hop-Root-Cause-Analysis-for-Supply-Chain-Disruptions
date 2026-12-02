# EXP-00 — Majority-Class Baseline

**Role:** Performance floor
**Status:** Complete · deterministic · no API calls
**Config:** `config/experiments/exp_00.yaml`
**Evaluation:** first 100 cases of `gold_200.parquet` (`bfeb38a57954b3db`)

---

## 1. Purpose

EXP-00 answers one question: **what accuracy is achievable by a system that ignores the input entirely and always returns the same answer?**

This is not a research result. It is the reference that makes every other result readable. An accuracy of 56% means one thing if a constant predictor achieves 20% and something entirely different if it achieves 50%. Reporting comparative results without a floor is a common weakness in applied machine learning, and EXP-00 exists to prevent it.

It also constrains what may be claimed. Any condition failing to exceed EXP-00 has demonstrated nothing, however sophisticated its architecture.

---

## 2. Design rationale

### The decision most write-ups skip

A majority-class baseline requires choosing **which distribution determines the constant prediction**, and the two available choices are not equivalent.

| Option | Predicted label | Legitimacy |
|---|---|---|
| **A** — majority of the *evaluation* set | Maximises the score | ❌ Uses test labels. This is an oracle, not a baseline |
| **B** — majority of the *training* distribution | Fitted on permitted data | ✅ Implemented |

On the 100-case subset these **diverge**, which makes the distinction concrete rather than academic:

| Predictor | Label | Score |
|---|---|---:|
| Best constant on this subset | `DEMAND_SURGE_WEATHER` (n=22) | 22.00% |
| **Training-pool majority** | `REPLENISHMENT_FAILURE` (n=20) | **20.00%** |

EXP-00 reports **20.00%**, which is genuinely *below* the best achievable constant prediction. That is correct. A baseline fitted on test labels is not a baseline.

### Source of the training distribution

The prediction is derived from `retrieval_pool.parquet` (20,001 cases), constructed by explicitly excluding every evaluation case. The exclusion is asserted at build time.

| Label | Pool count | Share |
|---|---:|---:|
| REPLENISHMENT_FAILURE | 5,320 | 26.60% |
| CHRONIC_UNDERSTOCK | 4,597 | 22.98% |
| DEMAND_SURGE_PROMO | 4,487 | 22.43% |
| DEMAND_SURGE_UNEXPLAINED | 2,985 | 14.92% |
| DEMAND_SURGE_WEATHER | 1,493 | 7.46% |
| LATE_REPLENISHMENT | 1,119 | 5.59% |

---

## 3. End-to-end flow

```
  retrieval_pool.parquet (20,001 cases, gold excluded)
            |
            v
  count labels  ->  majority = REPLENISHMENT_FAILURE (26.60%)
            |
            v
  +-------------------------------------------+
  |  for each of the 100 evaluation cases:    |
  |    ignore all evidence                    |
  |    predict  REPLENISHMENT_FAILURE         |
  |    rank     [RF, CHRONIC, PROMO]          |
  |    chain    canonical chain for RF        |
  |    confidence = 0.266 (pool frequency)    |
  +-------------------------------------------+
            |
            v
  results/raw/exp_00_seed42.parquet   (100 rows x 31 cols)
            |
            v
  evaluate() -> Task A + Task B + depth bands + faithfulness
            |
            v
  results/metrics/exp_00_seed42.json
```

---

## 4. Pseudocode

```
FUNCTION build_context(config):
    pool     <- load retrieval_pool          # excludes every gold case
    counts   <- frequency of each label in pool
    RETURN {
        majority_label : argmax(counts),
        ranked_labels  : labels sorted by frequency descending,
        majority_share : counts[argmax] / total
    }

FUNCTION exp00_majority(case, config, seed, context):
    # No feature of `case` is read. That is the point.
    label <- context.majority_label

    RETURN {
        pred_label      : label,
        pred_ranked     : context.ranked_labels[0:3],
        pred_chain      : CANONICAL_CHAIN[label],
        pred_verdict    : "diagnosis",
        pred_confidence : context.majority_share,
        latency         : elapsed
    }
```

The evaluation path is identical to every other condition: same gold set, same metric code, same result schema, same provenance fields. Nothing is special-cased.

---

## 5. Results

### Task A — root cause localisation (n = 100)

| Metric | Value |
|---|---:|
| Accuracy at rank 1 | **20.00%** |
| Accuracy at rank 3 | 47.00% |
| Macro F1 | **0.056** |
| Expected calibration error | 0.066 |

Rank-3 reaches 47.00% because the three most frequent training labels cover 47 of the 100 evaluation cases.

### Per class

| Class | n | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| REPLENISHMENT_FAILURE | 20 | 0.200 | **1.000** | 0.333 |
| LATE_REPLENISHMENT | 13 | 0.000 | 0.000 | 0.000 |
| DEMAND_SURGE_WEATHER | 22 | 0.000 | 0.000 | 0.000 |
| DEMAND_SURGE_PROMO | 15 | 0.000 | 0.000 | 0.000 |
| DEMAND_SURGE_UNEXPLAINED | 18 | 0.000 | 0.000 | 0.000 |
| CHRONIC_UNDERSTOCK | 12 | 0.000 | 0.000 | 0.000 |

### Task B — chain reconstruction (n = 64)

| Metric | Value |
|---|---:|
| Path precision | 0.380 |
| Path recall | 0.285 |
| Path F1 | 0.321 |
| Path F2 | 0.298 |
| **Exact match** | **0.000** |
| **Directional accuracy** | **0.000** |
| Hop completeness | 0.056 |

### Depth bands

| Band | n | acc@1 |
|---|---:|---:|
| 1–2 hops | 36 | 36.11% |
| 3 hops | 18 | **0.00%** |
| 4–6 hops | 46 | 15.22% |

### Faithfulness and efficiency

| Metric | Value |
|---|---:|
| Grounding rate | 1.000 |
| Invented nodes | 0 |
| Abstentions | 0 |
| Mean latency | 0.000005 s |
| Tokens | 0 |
| Cost | Nil |

---

## 6. Insights

### 6.1 The gap between accuracy and macro F1 is the lesson

Accuracy at rank 1 is 20.00%; macro F1 is **0.056**. A twentyfold difference.

Macro F1 averages across classes, so the five unpredicted classes weigh equally with the predicted one. A system can look tolerable on plain accuracy while failing five categories of six entirely. **This is why macro F1 and full per-class tables accompany accuracy for every condition in this study.**

### 6.2 Path F1 of 0.321 with exact match of 0.000

A casual reading of path F1 = 0.321 might suggest the baseline reconstructs roughly a third of each chain. It reconstructs none.

Path precision and recall are computed over node *sets*. Every chain in the schema terminates at `ExtendedStockout`, and both replenishment chains additionally share `OpenStockout`. Emitting the `REPLENISHMENT_FAILURE` chain therefore earns partial set overlap with every reference chain **purely through shared terminal nodes**.

The structural metrics expose this:

- **Directional accuracy 0.000** — not one adjacent predicted pair appears in correct relative order in any reference chain
- **Hop completeness 0.056** — intermediate nodes, which are what multi-hop diagnosis must recover, are almost never present
- **Exact match 0.000**

**Set-overlap path metrics are inflated by shared terminals and must never be reported alone.** EXP-00 provides the reference showing what they return when nothing has been recovered.

### 6.3 The 3-hop band scores exactly zero

The 3-hop band consists entirely of `DEMAND_SURGE_UNEXPLAINED`. `REPLENISHMENT_FAILURE` never appears there, so a constant predictor of RF scores zero by construction. This confirms depth-banded reporting behaves as intended, and that aggregate accuracy conceals substantial variation.

### 6.4 The task is non-trivial

At 20.00% against six classes, the floor sits close to the 16.67% expected from uniform guessing. The label distribution is therefore only mildly imbalanced, and no method can obtain a respectable score by exploiting class frequency. This is a desirable property in a benchmark and leaves real room for a method to demonstrate value.

### 6.5 Perfect grounding carries no credit

Grounding 1.000 is structural: the predictor emits a chain drawn from the declared vocabulary and is incapable of fabrication. The figure matters only as the reference against which generative conditions are read — any value below 1.000 later represents evidence that does not exist, measured against a baseline that cannot make the error.

---

## 7. What this experiment caught

EXP-00 was expected to score **17.50%**. It scored **21.50%** on the full 200-case set. The four-point discrepancy exposed an error in the design documentation, recorded as **D-013**.

The floor had been computed from **sampling strata** rather than **labels**. `FEEDBACK_LOOP` is a stratum, not a label; its 20 cases carry underlying labels `REPLENISHMENT_FAILURE` (18) and `LATE_REPLENISHMENT` (2). Counting by stratum gives a maximum of 35/200 = 17.50%; counting by label gives 43/200 = 21.50%.

Left uncorrected, every subsequent condition would have been compared against a floor four points too low. The regression test now asserts from the label column, so the error cannot recur.

**This justifies running the trivial baseline first.** The error was latent in the design and would have propagated silently into every comparison had a more complex condition been implemented first and its result accepted without a reference point.

---

## 8. Limitations

- A constant predictor has no mechanism for abstention, so abstention metrics are structurally zero rather than informative.
- Calibration error (0.066) rests on a single distinct confidence value and therefore one populated bin. Indicative only.
- The floor is specific to this 100-case subset. The 200-case floor is 21.50%.

---

## 9. Reproduction

```bash
python -m src.labeling.build_retrieval_pool     # if absent
python -m src.runner.run --exp exp_00 --limit 100
```

Deterministic, no API key required. Runtime under one second.

| Artefact | Path |
|---|---|
| Per-case results | `results/raw/exp_00_seed42.parquet` |
| Metrics | `results/metrics/exp_00_seed42.json` |
| Full 200-case run | `results/raw/exp_00_seed42_n200.parquet` |

---

## 10. Thresholds established for later conditions

| Metric | Must exceed |
|---|---:|
| Task A acc@1 | **20.00%** |
| Task A macro F1 | **0.056** |
| Task B directional accuracy | **0.000** |
| Task B hop completeness | **0.056** |

A condition exceeding 20.00% while failing to exceed 0.056 macro F1 has learned to favour the prevalent class rather than to diagnose — a foreseeable failure mode for any method exposed to an imbalanced distribution.
