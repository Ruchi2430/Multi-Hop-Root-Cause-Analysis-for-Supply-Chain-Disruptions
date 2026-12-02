# Gold Dataset — Construction Process and Flow

## How the 200-case evaluation set was built

**Built:** 25 September 2026
**Script:** `src/labeling/build_gold_200.py`
**Output:** `data/processed/gold_200.parquet` · `.xlsx` · `_manifest.json`
**Frozen at:** `SHA256[:16] = bfeb38a57954b3db`

---

## Contents

1. [What was built](#1-what-was-built)
2. [Why 200 cases](#2-why-200-cases)
3. [The five-step pipeline](#3-the-five-step-pipeline)
4. [Design decisions applied](#4-design-decisions-applied)
5. [Verification results](#5-verification-results)
6. [Output schema](#6-output-schema)
7. [Properties of the resulting set](#7-properties-of-the-resulting-set)
8. [Reproduction](#8-reproduction)
9. [What happens next](#9-what-happens-next)

---

## 1. What Was Built

A **200-case evaluation set** drawn from 4,500,000 operational records, stratified by root-cause class and causal chain depth, with every case carrying its raw hourly evidence so that human annotators can judge it independently.

| Property | Value |
|---|---|
| Cases | **200** |
| Columns | 36 |
| Task A corpus (localisation) | **200** |
| Task B corpus (chain reconstruction) | **125** |
| Cases from held-out final month | **40** |
| Cities represented | 15 |
| Stores represented | 178 |
| Products represented | 136 |
| Date range | 2024-03-28 → 2024-06-25 (full 90 days) |
| **Task A majority floor** | **21.50%** |
| **Task B majority floor** | **28.00%** |

---

## 2. Why 200 Cases

**Only the evaluation is constrained by annotation effort.** The causal graph is built from all 310,339 rule-labelled cases at zero annotation cost and zero LLM cost. A small evaluation set does not imply a small study.

The binding constraint is human time:

| | Cases | Annotators | Minutes each | Total |
|---|---:|---:|---:|---:|
| Annotation | 200 | 2 | 8 | **53 hours** |
| Adjudication | ~30 disputed | 1 | 12 | ~6 hours |

At 200 cases the design detects a medium effect (d ≈ 0.28) on Task A and d ≈ 0.36 on Task B at 80% power. Large differences between methods are measurable; small ones are not. This is stated in the thesis rather than discovered at viva.

---

## 3. The Five-Step Pipeline

```
   datasets/train.parquet   (4,500,000 rows × 19 cols)
              │
              ▼
   ┌──────────────────────────────────────────────────────┐
   │ STEP 1  FEATURE EXTRACTION                           │
   │   explode 24-hour arrays → onset, duration,          │
   │   pre-onset rate, mid-day restock flag               │
   │   → 4,500,000 rows, 30s                              │
   └──────────────────────────────────────────────────────┘
              │
              ▼
   ┌──────────────────────────────────────────────────────┐
   │ STEP 2  LABELLING  (frozen thresholds)               │
   │   entity-relative z-scores → disruption filter →     │
   │   7-class attribution → hop count → task assignment  │
   │   → 351,739 disruption-grade (7.82%)                 │
   │   → 310,339 attributable                             │
   └──────────────────────────────────────────────────────┘
              │
              ▼
   ┌──────────────────────────────────────────────────────┐
   │ STEP 3  STRATIFIED SAMPLING  (seed = 42)             │
   │   7 strata × class and depth                         │
   │   20% of each stratum drawn from held-out month      │
   │   → 200 cases, shuffled for annotation               │
   └──────────────────────────────────────────────────────┘
              │
              ▼
   ┌──────────────────────────────────────────────────────┐
   │ STEP 4  RAW EVIDENCE ATTACHMENT                      │
   │   rejoin hourly sales and stock arrays,              │
   │   humidity, wind — everything an annotator needs     │
   └──────────────────────────────────────────────────────┘
              │
              ▼
   ┌──────────────────────────────────────────────────────┐
   │ STEP 5  VERIFICATION  (9 assertions, all must pass)  │
   │   → parquet + xlsx + manifest with SHA256            │
   └──────────────────────────────────────────────────────┘
```

### Step 1 — Feature extraction

Each record holds two 24-element arrays: hourly sales and hourly stock status. These are exploded into the primitives every later rule needs.

| Derived field | Meaning |
|---|---|
| `onset` | First hour of the trading window (06:00–22:00) with no stock |
| `oos_hours` | Total hours without stock |
| `midday_restock` | Whether stock returned during trading — a 1→0 transition |
| `pre_sales` | Units sold before the shelf emptied |
| `pre_rate` | `pre_sales / hours_available` |

> **Why `pre_rate` and never `pre_sales`.** A stockout at 10:00 and one at 20:00 have very different exposure windows. Measured evidence: late-onset stockouts average 0.949 in pre-onset sales against 0.939 for a *full clean day* — near-identical totals achieved in far fewer hours. **The surge lives in the rate, not the total.** Using totals destroys the signal entirely.

### Step 2 — Labelling

**Entity-relative deviation first.** Raw covariates were measured to carry no discriminative signal — discount means are 0.911 / 0.911 / 0.916 across supply failures, demand-driven stockouts and unaffected days. Every feature is therefore expressed as deviation from that store-product's own history.

**Disruption filter.** 44.3% of all records contain some stockout; in fresh grocery, selling out is routine operation. A disruption is a stockout exceeding that series' *own* 90th percentile with a minimum of 3 hours.

```
4,500,000 records  →  351,739 disruption-grade  (7.82%)
```

**Seven-class attribution** using frozen thresholds (`surge_z = 1.0`, `chronic_freq_7d = 0.3`, `weather_z = 1.0`):

| Class | Rule | Pool |
|---|---|---:|
| `REPLENISHMENT_FAILURE` | Opens empty, stays empty | 73,140 |
| `LATE_REPLENISHMENT` | Opens empty, restocked later | 15,468 |
| `DEMAND_SURGE_WEATHER` | Rate surge with rainfall anomaly | 23,183 |
| `DEMAND_SURGE_PROMO` | Rate surge with promotion active | 69,613 |
| `DEMAND_SURGE_UNEXPLAINED` | Rate surge, no identified driver | 46,324 |
| `CHRONIC_UNDERSTOCK` | No surge, frequent prior stockouts | 71,308 |
| `FEEDBACK_LOOP` | Opens empty after a suppressed-demand day | 11,303 |

**Chain depth** assigned per class, with two adjustments: a censored-demand step is added where a surge is followed by a stockout of 4+ hours, and feedback cases are set to 6 hops. Cases with 3 or more hops join Task B.

> **A bug worth recording.** Feedback detection must compute `shift(1)` on the **full daily series**, never on the filtered disruption subset. Filtering first makes "previous row" mean "previous disruption" rather than "previous day", which undercounts badly — 3,898 instead of the correct 11,303. The script enforces the correct order and the docstring warns about it.

### Step 3 — Stratified sampling

Stratification targets **class and depth together**. Stratifying by class alone would have left too few deep-chain cases to evaluate Task B at all.

| Stratum | Pool | Sampled | Held-out month | Main period | Hops |
|---|---:|---:|---:|---:|---:|
| CHRONIC_UNDERSTOCK | 71,308 | 25 | 5 | 20 | 1 |
| REPLENISHMENT_FAILURE | 73,140 | 25 | 5 | 20 | 2 |
| LATE_REPLENISHMENT | 15,468 | 25 | 5 | 20 | 2 |
| DEMAND_SURGE_UNEXPLAINED | 46,324 | 35 | 7 | 28 | 3 |
| DEMAND_SURGE_WEATHER | 23,183 | 35 | 7 | 28 | 4 |
| DEMAND_SURGE_PROMO | 69,613 | 35 | 7 | 28 | 4 |
| FEEDBACK_LOOP | 11,303 | 20 | 4 | 16 | 6 |
| **Total** | | **200** | **40** | **160** | |

Every stratum draws 20% from the held-out final month (from 2024-05-27, day 61 of 90), satisfying the requirement that label accuracy can be compared across periods.

The result is shuffled with the same seed and an `annotation_order` column added, so annotators encounter cases in random order rather than grouped by class — which would otherwise leak the label through ordering.

### Step 4 — Raw evidence attachment

The source parquet is re-scanned and the raw hourly arrays rejoined for the 200 selected cases, along with humidity and wind. Without these the annotation dossiers cannot be built, because an annotator must see the actual hour-by-hour pattern rather than a derived summary.

### Step 5 — Verification

Nine assertions, all of which must pass or the build aborts.

---

## 4. Design Decisions Applied

Each step implements decisions frozen before construction.

| Decision | What it governs | Where applied |
|---|---|---|
| **D-001** | `surge_z 1.0` · `chronic_freq_7d 0.3` · `weather_z 1.0` | Step 2 labelling |
| **D-002** | Opening stockouts split by mid-day restock | Step 2 — `REPLENISHMENT_FAILURE` vs `LATE_REPLENISHMENT` |
| **D-003** | Hop counting; Task A / Task B separation | Step 2 — `hops`, `task` |
| **D-007** | 200 cases, stratified by class and depth | Step 3 — the seven strata |
| **D-010** | ≥40 cases from the held-out month | Step 3 — 20% quota per stratum |

No parameter in the script is a literal; all are read from `config/thresholds.yaml`.

---

## 5. Verification Results

| # | Assertion | Result |
|---|---|---|
| 1 | Exactly 200 cases | ✅ PASS |
| 2 | `case_id` unique | ✅ PASS |
| 3 | Strata counts match the declared plan exactly | ✅ PASS |
| 4 | At least 40 cases from the held-out month | ✅ PASS (40) |
| 5 | No `AMBIGUOUS` cases included | ✅ PASS |
| 6 | All cases disruption-grade | ✅ PASS |
| 7 | Task B corpus ≥ 100 | ✅ PASS (125) |
| 8 | No null hourly arrays | ✅ PASS |
| 9 | All feedback cases carry 6 hops | ✅ PASS |

The manifest records the seed, the threshold version, the strata, all nine check results, and the file hash.

---

## 6. Output Schema

36 columns across five groups.

**Identity** — `annotation_order`, `case_id`, `store_id`, `product_id`, `city_id`, `dt`

**Raw evidence** (what annotators see) — `hours_sale`, `hours_stock_status`, `discount`, `activity_flag`, `holiday_flag`, `precpt`, `avg_temperature`, `avg_humidity`, `avg_wind_level`

**Derived features** — `onset`, `oos_hours`, `has_oos`, `midday_restock`, `pre_sales`, `pre_rate`, `full_sales`, `oos_freq_7d`, `prev_oos_hours`, `prev_rate_z`

**Entity context** (for comparison against normal) — `own_mean_rate`, `own_p90_oos`, `rate_z`, `precpt_z`

**Labels and assignment** — `derived_label`, `is_feedback`, `is_disruption`, `hops`, `task`, `stratum`, `in_holdout_month`

> ⚠️ **The label fields must be stripped before dossiers are generated.** `derived_label`, `stratum`, `hops`, `task`, `is_feedback`, and all z-scored fields are forbidden in annotation packets — the dossier builder raises if any appear. Blind annotation is only blind if that is enforced mechanically.

Two files are written. The **parquet** preserves the arrays as real lists and is what the pipeline consumes. The **xlsx** flattens arrays to pipe-delimited strings for human inspection.

---

## 7. Properties of the Resulting Set

### Chain depth

| Hops | Cases | Task |
|---:|---:|---|
| 1 | 25 | A |
| 2 | 50 | A |
| 3 | 35 | A + B |
| 4 | 70 | A + B |
| 6 | 20 | A + B |

Task A = 200 · Task B = 125 (62.5%).

### Majority-class floors

Both landed exactly on the pre-registered targets:

| Task | Floor | Majority class |
|---|---:|---|
| A | **21.50%** | DEMAND_SURGE_UNEXPLAINED |
| B | **28.00%** | DEMAND_SURGE_UNEXPLAINED |

### Severity

Mean `oos_hours` is **12.47** against a corpus mean of 3.18 — expected, since these are disruption-grade cases beyond each series' own 90th percentile. Mean `rate_z` is 0.80, reflecting the mix of surge-driven and supply-driven causes.

### ⚠️ Geographic concentration — a property to declare, not a fault

| City | Gold cases |
|---:|---:|
| 0 | **94** |
| 13 | 27 |
| 12 | 19 |
| 6 | 11 |
| 3, 16 | 10 each |
| 11 | 8 |
| 2, 14 | 5 each |
| 1, 15 | 3 |
| 4 | 2 |
| 5, 7, 17 | 1 each |
| **8, 9, 10** | **0** |

**City 0 holds 47% of the gold set**, and three cities have no representation.

This is inherited from the source data — city 0 contains far more stores and therefore far more disruption cases — and stratifying additionally by city was rejected because 18 cities × 7 strata is 126 cells for 200 cases, which is not viable.

**Consequence for the spatial hold-out (EXP-06).** The hold-out cities must be declared in advance. Taking the six highest city identifiers `{12, 13, 14, 15, 16, 17}` yields **65 gold cases** for testing and 135 for training — workable, and pre-registered here before any model runs.

At n = 65 the spatial hold-out detects only large effects (d ≈ 0.49). **EXP-06 results are therefore descriptive, not inferential**, and must be reported with confidence intervals and an explicit statement that the subset is underpowered for significance testing. The same applies to EXP-07 at n = 40 (d ≈ 0.63).

This is a limitation of the scale, declared in advance rather than discovered afterwards.

---

## 8. Reproduction

```bash
cd "C:/Users/Akshat/Downloads/Ruchikka"
python -m src.labeling.build_gold_200
```

Runtime ≈ 90 seconds. Deterministic: seed 42 throughout, including the shuffle.

**Verify the set has not changed:**

```bash
python -c "import hashlib,pathlib; \
print(hashlib.sha256(pathlib.Path('data/processed/gold_200.parquet').read_bytes()).hexdigest()[:16])"
# Expected: bfeb38a57954b3db
```

Any deviation means either the thresholds or the source data changed, and every downstream result is invalidated.

---

## 9. What Happens Next

```
gold_200.parquet
      │
      ├──► M6  DOSSIER GENERATION
      │      strip all label and z-score fields,
      │      add own-baseline and peer profiles
      │      → 200 one-page packets
      │
      ├──► 10-CASE PILOT  (Week 3)
      │      both annotators label the same 10
      │      poor agreement → revise instrument BEFORE scaling
      │
      ├──► FULL ANNOTATION  (Weeks 3–6, background)
      │      annotator 1: candidate
      │      annotator 2: supervisor  (research personnel,
      │                   so no human-subjects review)
      │      → Cohen's κ reported
      │
      ├──► ADJUDICATION
      │      third party resolves disagreements
      │      → gold labels frozen and hashed
      │
      └──► EVALUATION  (Weeks 6–7)
             EXP-00 … EXP-08, ABL-01 … ABL-09
             every method sees these identical 200 cases
```

**Two rules that must hold from here.**

The derived labels are **never adjusted** to match the human annotations. Agreement between them is a reported result — it measures how good the derivation rule is, and it caps achievable performance. Tuning the rule to match gold would contaminate the test set and invalidate every number.

The gold set is **frozen**. Its hash is recorded. Adding, removing or relabelling a case after experiments begin requires a new version, a new hash, and disclosure in the thesis.

---

## Summary

| | |
|---|---|
| **Input** | 4,500,000 records, 19 columns |
| **Pipeline** | 5 steps, ~90 seconds, fully deterministic |
| **Output** | 200 cases, 36 columns, 9 assertions passed |
| **Task A** | 200 cases · floor 21.50% |
| **Task B** | 125 cases · floor 28.00% |
| **Held-out month** | 40 cases |
| **Frozen at** | `SHA256[:16] = bfeb38a57954b3db` |

Every parameter came from a decision frozen before the build. Every assertion was declared before it was run. The single unexpected property — geographic concentration in city 0 — is documented here, with its consequence for the spatial hold-out pre-registered rather than resolved after seeing results.
