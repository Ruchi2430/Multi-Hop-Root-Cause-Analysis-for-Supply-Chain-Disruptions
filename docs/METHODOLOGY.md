# GenAI-Based Multi-Hop Root Cause Analysis for Supply Chain Disruptions

## Thesis-Ready Methodology and End-to-End Implementation Plan

**Status:** Supervisory revision of the submitted proposal
**Date:** 25 September 2026
**Submission deadline:** 2 December 2026 (~10 working weeks)
**Scope of this document:** Replaces Section 7 (Research Methodology) of the submitted proposal and adds the implementation detail required to write code.

---

## Table of Contents

1. [Supervisor's Preface](#1-supervisors-preface)
2. [Dataset Audit](#2-dataset-audit-measured-not-assumed)
3. [The Bridging Problem and the Two-Regime Solution](#3-the-bridging-problem-and-the-two-regime-solution)
4. [System Architecture](#4-system-architecture)
5. [Ground Truth Derivation](#5-ground-truth-derivation-the-spine)
6. [Causal Knowledge Graph Construction](#6-causal-knowledge-graph-construction)
7. [Multi-Hop Retrieval and LLM Reasoning](#7-multi-hop-retrieval-and-llm-reasoning)
8. [Evaluation Design](#8-evaluation-design)
9. [Repository Structure and Build Order](#9-repository-structure-and-build-order)
10. [Ten-Week Plan](#10-ten-week-plan)
11. [Risk Register](#11-risk-register)
12. [Corrections Required in the Submitted Proposal](#12-corrections-required-in-the-submitted-proposal)

---

## 1. Supervisor's Preface

The topic is sound and the three datasets are now locked, so this methodology is built around what you actually have rather than around what would have been ideal.

One structural fact governs every decision below, and you must state it openly in the thesis rather than let an examiner discover it:

> **The three datasets share no joinable entity key.** They come from different companies, different countries, different time windows and different granularities. No supplier in the network dataset ships to any store in the retail dataset, and no courier in the logistics dataset carries any of those shipments.

The submitted proposal implicitly assumed these datasets could be chained into one causal path. They cannot. If you build the thesis on that assumption it fails at viva on a single question.

What the profiling below shows, however, is that **each dataset independently contains genuine multi-hop causal structure with derivable ground truth.** That is enough for a strong thesis, provided you are explicit about which claims rest on observed data and which rest on a declared bridging ontology. The design that follows separates those two regimes cleanly and evaluates them separately.

The central intellectual move is this: **statistical and temporal evidence establishes causal structure; the language model retrieves, ranks, narrates and abstains over that structure — and you measure how often it fabricates.** This is defensible against the standing critique that LLMs do not perform causal inference, because the architecture assumes that critique is correct.

---

## 2. Dataset Audit (Measured, Not Assumed)

Every figure below was computed directly from the files in `datasets/`. Reproduce with `src/profiling/`.

### 2.1 Layer 1 — Supplier Network

`Topic 2 - supplychainKG_disruption_dataset.csv`

| Property | Value |
|---|---|
| Rows (edges) | 17,474 |
| Distinct firms | 6,495 |
| Suppliers / Customers | 1,223 / 6,426 |
| **Firms that are both** | **1,154** |
| Directed edges | 17,341 |
| Nodes with ≥2-hop downstream reach | 1,123 |
| Nodes with ≥3-hop downstream reach | 1,117 |
| Supplier industries / countries | 23 / 57 |
| Customer industries / countries | 24 / 100 |
| Acyclic? | **No** — contains cycles |

**Relationship columns are near-constant** and carry almost no information: `Relationship1` is `suppliesTo` (17,444) or `owns` (30); `Relationship2` is always `locatedIn`; `Relationship3` is always `operatesIn`. Treat only the Supplier→Customer edge plus industry and country attributes as informative.

**Verdict.** This is the most pleasant surprise in the audit. Because 1,154 firms appear on both sides, the graph genuinely chains: `A → B → C → D` paths exist at scale, with 1,117 nodes having three-hop downstream reach. This gives you **real multi-tier topology**.

**Critical limitation.** There are **no timestamps and no events**. The dataset says who supplies whom; it never says anything went wrong, or when. It supplies network *structure*, never disruption *dynamics*. Any temporal propagation across this layer must be simulated, and labelled as such.

### 2.2 Layer 2 — Logistics / Last-Mile Delivery

`Topic 2 - delivery_delay.csv` (LaDe)

| Property | Value |
|---|---|
| Rows (orders) | 472,419 |
| Distinct orders | 472,419 (one row each) |
| Delivery stations (`from_dipan_id`) | 134 |
| Cities | 3 |
| Couriers (`delivery_user_id`) | 1,870 |
| AOIs (delivery areas) | 23,659 |
| Days (`ds`) | **15** (318–331, 401 → 18 Mar – 1 Apr) |
| `typecode` nulls | 1,360 |
| **`sign_lng` / `sign_lat`** | **100% null — unusable** |

Delivery duration (`sign_time − receipt_time`), in minutes:

| Stat | Value |
|---|---|
| Median | 93 |
| p75 | 165 |
| p90 | 288 |
| p95 | 486 |
| p99 | 1,788 |
| Negative (cross-midnight artefacts) | 66 |
| Usable in 0–1440 min | 465,384 (98.5%) |

Workload distributions:

| Unit | Median | p90 | p99 | Max |
|---|---|---|---|---|
| Orders per courier per day | 22 | 42 | 58 | 99 |
| Orders per AOI per day | 2 | 7 | 22 | 86 |

**Timestamps carry no year** (format `03-18 13:35:00`). Impute 2024 consistently; the `ds` field confirms day ordering.

**Verdict.** Usable and rich. Courier workload varies 1–99 orders/day, which is a genuine causal factor for delay. Station and AOI give two more aggregation levels. 

**Critical limitations.** Only **15 days** — too short for seasonality and marginal for Granger testing. Null sign coordinates kill any distance-travelled feature; you can only use POI-to-receipt distance. This is **last-mile B2C delivery**, structurally *downstream* of a retail store, so it cannot be a causal parent of a store stockout. Say this explicitly.

### 2.3 Layer 3 — Retail Demand and Stockouts

`train.parquet` (FreshRetailNet-50K)

| Property | Value |
|---|---|
| Rows (store × product × day) | 4,500,000 |
| Columns | 19 |
| Hourly observations | ~108,000,000 |
| Date range | 2024-03-28 → 2024-06-25 (**90 days**) |
| Cities / stores / products | 18 / 898 / 865 |
| Nulls in `dt`, `sale_amount` | 0 |
| Rows with ≥1 stockout hour (06–22) | 1,992,006 (**44.3%**) |
| Mean stockout hours per row | 3.18 |
| Max stockout hours per row | 16 (full window) |

Array columns `hours_sale` (float) and `hours_stock_status` (int) each hold 24 hourly values. `hours_sale` needs only 2 decimal places.

**Stockout onset-hour distribution** (measured on a 400,000-row sample; 181,435 rows with stockouts):

| Onset hour | Share | Reading |
|---|---|---|
| **06 (opening)** | **7.8%** | **Opened already out of stock → replenishment failure** |
| 07–09 | 7.0% | Early depletion |
| 10–15 | 38.7% | Midday depletion |
| **16–18** | **28.5%** | **Evening rush peak → demand surge** |
| 19–22 | 18.0% | Late depletion |

**Verdict.** This is your strongest dataset and the anchor of the thesis. The onset-hour distribution is clearly bimodal — a spike at hour 6 and a second peak at 16–18 — and those two modes correspond to *structurally different causes*. That separation is what makes derivable ground truth possible (Section 5).

**Critical findings that shape the design:**

1. **44.3% stockout rate means stockouts are routine, not disruptions.** In fresh grocery, daily sell-out is normal operations. You *cannot* define "stockout occurred" as your disruption symptom — you would label nearly half the dataset as disrupted. Section 5.1 defines a sharper symptom.

2. **Covariates are weak discriminators.** Measured means across the three outcome groups:

   | Group | n | discount | activity_flag | precpt |
   |---|---|---|---|---|
   | Opens stocked-out | 14,225 | 0.911 | 0.422 | 3.06 |
   | Demand-driven | 167,210 | 0.911 | 0.426 | 3.22 |
   | Clean | 218,565 | 0.916 | 0.391 | 3.20 |

   These are nearly identical. **Raw covariate values will not separate causes.** You must work in *deviation from each store-product's own baseline*, not absolute values. Build this into the feature layer from day one — it is the difference between a working model and a flat one.

3. **90 days limits temporal methods.** Enough for day-of-week effects and short-lag Granger tests; not enough for seasonality.

### 2.4 Cross-Dataset Joinability — Formal Statement

| Pair | Shared key? | Overlapping time? | Same geography? |
|---|---|---|---|
| L1 Supplier ↔ L2 LaDe | None | N/A (L1 has no time) | No |
| L1 Supplier ↔ L3 Retail | None | N/A | No |
| L2 LaDe ↔ L3 Retail | None | 18 Mar–1 Apr vs 28 Mar–25 Jun (**5-day nominal overlap, different years unconfirmed, different entities**) | 3 CN cities vs 18 CN cities, no confirmed match |

**Conclusion: no observed cross-layer causal edge exists in this data.** Section 3 is the honest response.

---

## 3. The Bridging Problem and the Two-Regime Solution

Your topic promises chains spanning *suppliers → logistics → inventory → demand*. The data supports rich chains **within** each layer but contains **zero observed edges between** layers.

Rather than fake the join, run **two evaluation regimes** and report them separately.

### Regime A — Intra-Layer (Real Data, Real Labels)

Chains confined to one layer, built from observed events, evaluated against derived and expert-validated ground truth.

| Layer | Example real chain | Hops |
|---|---|---|
| L3 Retail | `Rain anomaly → demand rate surge → early depletion → extended stockout → censored demand → understated next-day forecast → repeat stockout` | 4–6 |
| L2 Logistics | `Station volume spike → courier overload (42+ orders) → dwell-time increase → late sign-off` | 3–4 |
| L1 Supplier | Topology only — no events | — |

**Regime A carries your headline results.** All claims about accuracy, faithfulness and calibration are reported here.

### Regime B — Cross-Layer (Declared Ontology + Controlled Injection)

To demonstrate the full multi-hop capability the topic promises, construct cross-layer edges through an **explicitly declared bridging ontology**, then inject controlled disruptions whose true propagation path you know because you planted it.

```
L1  Supplier firm (real topology, 1,117 nodes with 3-hop reach)
      │  [DECLARED BRIDGE — supplier industry → product category]
      ▼
L2  Delivery station / courier capacity (real delay dynamics)
      │  [DECLARED BRIDGE — station service area → store cluster]
      ▼
L3  Store replenishment → stockout (real demand dynamics)
```

**Non-negotiable honesty requirements:**

- Every bridge edge is tagged `provenance="declared"` in the graph; every intra-layer edge is tagged `provenance="observed"`.
- Every reported Regime B metric is labelled semi-synthetic in the table caption.
- The thesis states plainly that Regime B demonstrates *framework capability*, not *empirical propagation in this data*.
- Regime B results never appear in the abstract as if they were empirical findings.

This structure is defensible. Concealing it is not — and it converts your weakest point into a methodological contribution, because a reproducible protocol for evaluating cross-domain causal reasoning under declared bridges is itself novel.

---

## 4. System Architecture

Seven modules. Modules 1–4 are deterministic and auditable. Only Module 6 invokes a language model.

```
┌──────────────────────────────────────────────────────────────┐
│  M1  INGEST & NORMALISE                                      │
│      parquet/CSV → typed event log (Parquet, partitioned)    │
├──────────────────────────────────────────────────────────────┤
│  M2  BASELINE & DEVIATION ENGINE                             │
│      per store-product / courier / station conditional means │
│      → z-scores, NOT raw covariates  (see §2.3 finding 2)    │
├──────────────────────────────────────────────────────────────┤
│  M3  GROUND TRUTH LABELLER                                   │
│      Tier-1 silver (rule-derived)  → §5                      │
│      Tier-2 gold   (blind, human)  → §5.4                    │
│      Tier-3 synthetic (injected)   → §5.5                    │
├──────────────────────────────────────────────────────────────┤
│  M4  CAUSAL GRAPH BUILDER                                    │
│      temporal precedence + ontology filter                   │
│      + statistical weighting (lift/Granger, BH-corrected)    │
│      → Neo4j                                                 │
├──────────────────────────────────────────────────────────────┤
│  M5  PATH RETRIEVAL ENGINE                                   │
│      backward traversal, hop budget, beam search, ranking    │
├──────────────────────────────────────────────────────────────┤
│  M6  LLM REASONING LAYER                                     │
│      rank → narrate (edge-ID grounded) → abstain             │
├──────────────────────────────────────────────────────────────┤
│  M7  EVALUATION HARNESS                                      │
│      metrics · baselines · ablations · calibration           │
└──────────────────────────────────────────────────────────────┘
```

---

## 5. Ground Truth Derivation (The Spine)

**Build this before anything else.** Without it you have no metrics, no results chapter, and no thesis. This section is also your strongest claimed contribution: there is no accepted benchmark for multi-hop supply chain RCA, and you are constructing one.

### 5.1 Defining the Symptom (Fixing the 44.3% Problem)

A raw stockout is routine. Define a **disruption-grade stockout** as a stockout that is anomalous *for that store-product*:

```python
# A store-product-day is a disruption case iff BOTH hold:
#   (a) stockout duration exceeds the series' own 90th percentile, AND
#   (b) duration >= 3 hours (absolute floor, removes trivial series)

dur = stock_hour6_22_cnt
p90 = dur.groupby(['store_id','product_id']).transform(lambda s: s.quantile(0.90))
is_disruption = (dur > p90) & (dur >= 3)
```

**Measured yield: 351,739 cases = 7.82% of rows**, against 44.3% experiencing routine depletion. Threshold pre-registered and **frozen on 25 September 2026** in `config/thresholds.yaml`, selected from 12 configurations against criteria declared in advance.

### 5.2 Layer 3 Root-Cause Rule (Retail)

The onset-hour bimodality measured in §2.3 drives a four-class attribution. Applied to every disruption case:

```python
onset      = first hour in 06..22 where hours_stock_status == 1
pre_sales  = sum(hours_sale[6:onset])
pre_rate   = pre_sales / max(onset - 6, 1)
base_rate  = baseline hourly sale rate for (store, product, dow)
rate_z     = (pre_rate - base_rate) / base_std

precpt_z   = z-score of precpt vs that city's 90-day distribution
promo      = (discount < 1.0) or (activity_flag == 1)
```

| Root cause label | Rule | Interpretation |
|---|---|---|
| `REPLENISHMENT_FAILURE` | `onset == 6` and no mid-day restock | Opened empty and stayed empty — delivery never arrived. **82,683 cases (23.51%)** |
| `LATE_REPLENISHMENT` | `onset == 6` and stock returns later | Opened empty but restocked during the day — delivery was late, not missing. **17,228 cases (4.90%)** |
| `DEMAND_SURGE_WEATHER` | `onset > 6` and `rate_z > 1.5` and `precpt_z > 1.5` | Weather-driven surge drained stock early. |
| `DEMAND_SURGE_PROMO` | `onset > 6` and `rate_z > 1.5` and `promo` | Promotion-driven surge. |
| `DEMAND_SURGE_UNEXPLAINED` | `onset > 6` and `rate_z > 1.5` and neither above | Surge with no identified exogenous driver. |
| `CHRONIC_UNDERSTOCK` | `onset > 6` and `rate_z <= 1.5` and 7-day stockout frequency > 0.5 | Persistent under-allocation, not an event. |
| `AMBIGUOUS` | otherwise | **Excluded from gold; used to test abstention.** |

The `AMBIGUOUS` class is deliberate and valuable — it is your natural test set for the abstention capability in §7.3. Do not force every case into a label.

**Multi-hop chain construction.** Each label expands to a full path, which is what the model must recover:

```
DEMAND_SURGE_WEATHER →
  PrecipitationAnomaly(city, d)
    → DemandRateSurge(store, product, d)
      → EarlyDepletion(store, product, d, onset)
        → ExtendedStockout(store, product, d, duration)
          → CensoredDemand(store, product, d)
            → UnderstatedForecast(store, product, d+1)     [if next day also stocks out]
```

The censored-demand → understated-forecast → repeat-stockout tail is a **genuine feedback loop documented in this dataset's own design**, and recovering it is a 5–6 hop chain on entirely real data. This is the single most valuable chain type in the thesis. Prioritise it.

### 5.3 Layer 2 Root-Cause Rule (Logistics)

Symptom: `delivery_duration > p90` for that station-hour. Attribution by standardised excess, largest contributor wins:

```python
duration = sign_time - receipt_time            # minutes
courier_load_z = z(orders per courier that day)          # median 22, p90 42
aoi_volume_z   = z(orders per AOI that day)              # median 2,  p90 7
station_load_z = z(orders per dipan that day)
dist_km        = haversine(poi_lng/lat, receipt_lng/lat) # sign coords unusable
```

| Root cause label | Rule |
|---|---|
| `COURIER_OVERLOAD` | `courier_load_z` is max and > 1.5 |
| `AOI_CONGESTION` | `aoi_volume_z` is max and > 1.5 |
| `STATION_BACKLOG` | `station_load_z` is max and > 1.5 |
| `LONG_DISTANCE` | `dist_km` above p90 and others below 1.5 |
| `AMBIGUOUS` | no factor exceeds 1.5 |

Chain: `StationVolumeSpike(dipan, d) → CourierOverload(courier, d) → DwellTimeIncrease(order) → LateSignOff(order)`.

### 5.4 Tier 2 — Gold Set (Blind Human Annotation)

| Parameter | Specification |
|---|---|
| Size | 150–200 cases (100 minimum if time-pressed) |
| Stratification | By layer, by root-cause class, by chain length |
| Annotators | 2 independent (you + supervisor/peer); 3 preferred |
| Blinding | Annotators see **raw evidence only** — never model output, never the silver label |
| Instrument | Fixed node-type vocabulary; select root cause + ordered chain; free-text rationale optional |
| Agreement | Report Cohen's κ (2 raters) or Fleiss' κ (3+); adjudicate disagreements with a third party |
| Ethics | **Start clearance in Week 0** if annotators are external — lead time is the risk, not effort |

**Dossier format** (one page per case): raw hourly arrays, computed stage lags, the series' own baselines, covariates, and peer comparison. No labels, no model output.

**Silver-vs-gold agreement is itself a reported result.** If the rule disagrees with experts, report where and why. **Do not tune the rule to match gold** — that contaminates the test set.

### 5.5 Tier 3 — Synthetic Injection (Controlled Probes Only)

Plant disruptions with known propagation:

- **L3:** force `hours_stock_status[6:6+k] = 1` for store `s`, product `p`, day `d`.
- **L2:** inflate courier `c`'s day-`d` load by `+k` orders.
- **L1:** remove firm `f` from the network and propagate downstream over real topology.

Used **only** for hop-depth sensitivity, noise robustness, confounder resistance and Regime B end-to-end tests. **Never for headline numbers.**

### 5.6 Tier Summary

| Tier | Source | Size | Used for |
|---|---|---|---|
| Silver | Rule-derived (§5.2, §5.3) | 10k–40k cases | Development, tuning, statistical power |
| **Gold** | Blind human annotation | 150–200 | **All headline results** |
| Synthetic | Controlled injection | As needed | Ablations, stress tests, Regime B |

---

## 6. Causal Knowledge Graph Construction

### 6.1 Node Schema

| Layer | Node type | Key attributes |
|---|---|---|
| L1 | `Firm` | name, industry, country |
| L1 | `Industry`, `Country` | name |
| L2 | `Station`, `Courier`, `AOI`, `Order` | id, city, date |
| L2 | `CourierOverload`, `AOICongestion`, `StationBacklog`, `LateSignOff` | z-score, date |
| L3 | `Store`, `Product`, `City`, `CategoryL1/L2/L3` | id |
| L3 | `PrecipitationAnomaly`, `PromoEvent`, `HolidayEvent` | z-score, date |
| L3 | `DemandRateSurge`, `EarlyDepletion`, `ExtendedStockout` | rate_z, onset, duration |
| L3 | `CensoredDemand`, `UnderstatedForecast` | magnitude |

### 6.2 Edge Construction — Three Hard Filters, In Order

**Filter 1 — Temporal precedence (free, eliminates most spurious candidates):**

```python
assert cause.timestamp < effect.timestamp
```

For same-day events use hour resolution; the hourly arrays make this exact. This filter alone does more work than any statistical test.

**Filter 2 — Ontological admissibility.** A hand-authored type-level DAG declares which edge types may exist at all:

```yaml
# config/ontology.yaml  — the domain prior, published and auditable
allowed_edges:
  - {from: PrecipitationAnomaly, to: DemandRateSurge,      layer: L3, provenance: observed}
  - {from: PromoEvent,           to: DemandRateSurge,      layer: L3, provenance: observed}
  - {from: DemandRateSurge,      to: EarlyDepletion,       layer: L3, provenance: observed}
  - {from: EarlyDepletion,       to: ExtendedStockout,     layer: L3, provenance: observed}
  - {from: ExtendedStockout,     to: CensoredDemand,       layer: L3, provenance: observed}
  - {from: CensoredDemand,       to: UnderstatedForecast,  layer: L3, provenance: observed}
  - {from: UnderstatedForecast,  to: ExtendedStockout,     layer: L3, provenance: observed, lag_days: 1}
  - {from: StationBacklog,       to: CourierOverload,      layer: L2, provenance: observed}
  - {from: CourierOverload,      to: LateSignOff,          layer: L2, provenance: observed}
  - {from: AOICongestion,        to: LateSignOff,          layer: L2, provenance: observed}
  - {from: Firm,                 to: Firm,                 layer: L1, provenance: observed, rel: suppliesTo}
  # --- DECLARED BRIDGES (Regime B only) ---
  - {from: FirmDisruption,       to: StationBacklog,       bridge: true, provenance: declared}
  - {from: LateSignOff,          to: ReplenishmentFailure, bridge: true, provenance: declared}

forbidden_edges:
  - {from: ExtendedStockout,     to: PrecipitationAnomaly}   # effect cannot cause weather
  - {from: LateSignOff,          to: StationBacklog}         # reverse of allowed
```

**Filter 3 — Statistical weighting.** For surviving candidates:

```python
# Conditional lift with confounder stratification
strata = ['city_id', 'dow', 'category_l1']
lift   = P(effect | cause, strata) / P(effect | ~cause, strata)

# Granger causality where genuine series exist
#   L3: 90 days, max_lag = 7
#   L2: 15 days, max_lag = 3   (short series — report this limitation)

# Multiple-comparison control — you run thousands of tests
from statsmodels.stats.multitest import multipletests
reject, p_adj, _, _ = multipletests(p_values, alpha=0.05, method='fdr_bh')
```

Attach to every edge: `weight`, `ci_low`, `ci_high`, `p_adj`, `n_support`, `provenance`. **Prune edges failing BH correction.**

### 6.3 Structure Validation (Optional, High Value)

Run PC or FCI (`causal-learn`) within strata, supplying the ontology as background knowledge:

```python
from causallearn.search.ConstraintBased.PC import pc
cg = pc(data, alpha=0.05, background_knowledge=bk)  # bk from ontology.yaml
```

Compare the learned skeleton against your declared ontology. **Disagreements are findings, not failures** — an edge the data insists on that your ontology forbade is one of the more interesting results this thesis can report.

### 6.4 Storage

Neo4j. Index `(:Event {store_id, product_id, dt})` and `(:Firm {name})`. Persist edge provenance so retrieval can filter `observed` vs `declared`.

---

## 7. Multi-Hop Retrieval and LLM Reasoning

### 7.1 Retrieval (Module 5, No LLM)

Backward traversal from the symptom node:

```python
def retrieve_paths(symptom, max_hops=5, beam=20, min_weight=0.1, allow_declared=False):
    """Enumerate candidate causal paths backwards from an observed symptom.

    Returns paths ranked by aggregate edge evidence. No LLM involved —
    this stage must be measured independently via recall@k.
    """
    frontier = [(symptom, [], 1.0)]
    complete = []
    for _ in range(max_hops):
        scored = []
        for node, path, score in frontier:
            for edge in incoming_edges(node, min_weight, allow_declared):
                if edge.source.timestamp >= node.timestamp:
                    continue                       # temporal precedence
                new = (edge.source, path + [edge], score * edge.weight)
                scored.append(new)
                if is_root_candidate(edge.source):
                    complete.append(new)
        frontier = sorted(scored, key=lambda x: -x[2])[:beam]   # beam prune
    return sorted(complete, key=lambda x: -x[2])
```

**Measure `recall@k` before wiring in the LLM.** If the true path is not in the retrieved set, no amount of prompting recovers it. This is the Week 4 gate.

### 7.2 Reasoning (Module 6)

The model gets three jobs and no others:

1. **Rank** retrieved candidate paths.
2. **Narrate** the chosen path in business language.
3. **Abstain** when evidence is insufficient.

Enforce structured output so fabrication is mechanically detectable:

```json
{
  "verdict": "diagnosis" | "insufficient_evidence",
  "root_cause": {"node_id": "...", "label": "DEMAND_SURGE_WEATHER"},
  "path": [
    {"edge_id": "e_88213", "from": "...", "to": "...", "claim": "..."}
  ],
  "narrative": "...",
  "confidence": 0.0,
  "evidence_refs": ["e_88213", "e_88214"]
}
```

**Grounding check (automated, post-hoc):**

```python
hallucinated = [e for e in output.evidence_refs if e not in graph.edge_ids]
grounding_rate = 1 - len(hallucinated) / max(len(output.evidence_refs), 1)
```

This is your **headline safety metric**. Report it prominently.

### 7.3 Abstention

The system must emit `insufficient_evidence` when no retrieved path clears threshold. Your `AMBIGUOUS` cases from §5.2 are the natural positive set. Abstention is rarely reported in this literature and is cheap to evaluate — treat it as a contribution.

### 7.4 Model Configuration

- Name and **pin the exact model version**; record temperature and all decoding parameters.
- Run every generative condition at **three seeds**; report variance. A single-run LLM number is not evidence.
- Budget roughly 4–6M tokens across development and final runs. **State the cost in the thesis** — the submitted proposal has no budget line at all.
- On an RTX 3060 (8 GB VRAM) you can run a quantised 7–8B model, which is exactly where multi-hop reasoning degrades. Prefer an API model for headline results and use the local model as an ablation arm.

---

## 8. Evaluation Design

### 8.1 Metrics

Every metric is computable against a defined tier. This was not true of Table 2 in the submitted proposal.

| Metric | Definition | Tier |
|---|---|---|
| Localisation acc@1 / acc@3 | True root node ranked 1st / in top 3 | Gold, Silver |
| Path precision / recall / F1 | Edge-set overlap with reference chain | Gold, Silver |
| Exact path match | Full chain identical including order | Gold |
| Directional accuracy | Share of hops with correct orientation | Gold |
| Hop completeness | Share of reference intermediate nodes recovered | Gold |
| **Grounding rate** | Share of `evidence_refs` that exist in graph | All |
| Abstention P / R | Correctness of `insufficient_evidence` | AMBIGUOUS cases |
| Calibration (ECE) | Stated confidence vs empirical accuracy | Gold |
| Retrieval recall@k | True path present in retrieved set | Gold, Silver |
| Expert rating 1–5 | Blind plausibility, 2 raters, κ reported | Gold sample |
| Latency / token cost | Per diagnosis | All |

Report **F1 and F2** as the submitted proposal promises — but note correctly that F2 weights recall twice precision (the proposal defines it wrongly as "balanced").

### 8.2 Baselines — Each Removes One Component

| Baseline | Tests whether… |
|---|---|
| Flat LLM (symptom + raw records, no graph) | …the knowledge graph earns its place |
| Naive vector RAG (chunk, embed, top-k) | …structure beats similarity |
| Statistical only (highest-lift / decision tree) | …the language model earns its place |
| Graph traversal only (max-weight path, no LLM) | …guided reasoning beats mechanical traversal |
| Process-mining RCA (variant analysis) *(if time)* | …you beat the established discipline for this problem |

The submitted proposal's baselines (`single-hop RCA`, `naive RAG`, `double-hop RAG`, `normal grounding`) are mostly ablations of your own method. Replace as above; "double-hop RAG" moves to the ablation table.

### 8.3 Ablations (Reported Separately)

Hop budget 1/2/3/4/5 · temporal filter removed · ontology removed · statistical weights removed · abstention removed · beam width · local vs API model · Regime A vs Regime B.

### 8.4 Statistical Reporting

Fix test-set size in advance. Report confidence intervals, not bare point estimates. Three seeds per generative condition. Bootstrap CIs for gold-set metrics given small *n*.

---

## 9. Repository Structure and Build Order

```
Ruchikka/
├── datasets/
│   ├── train.parquet                                   # L3, 4.5M rows
│   ├── Topic 2 - delivery_delay.csv                    # L2, 472k rows
│   ├── Topic 2 - supplychainKG_disruption_dataset.csv  # L1, 17k edges
│   └── Topic 2 - stockout_freshretailnet.xlsx          # Excel-capped view
├── docs/
│   └── METHODOLOGY.md                                  # this file
├── config/
│   ├── ontology.yaml           # §6.2 — the domain prior
│   ├── thresholds.yaml         # PRE-REGISTERED, frozen Week 2
│   └── model.yaml              # pinned model version, seeds, decoding
├── src/
│   ├── profiling/              # M0  dataset audit (reproduces §2)
│   ├── ingest/                 # M1  → typed event log
│   │   ├── retail.py           #     parquet → events (hourly arrays)
│   │   ├── logistics.py        #     LaDe → events (impute year, drop null coords)
│   │   └── supplier.py         #     KG edges → firm network
│   ├── baselines/              # M2  conditional baselines & z-scores
│   ├── labeling/               # M3  ground truth
│   │   ├── symptom.py          #     §5.1 disruption-grade definition
│   │   ├── retail_rules.py     #     §5.2
│   │   ├── logistics_rules.py  #     §5.3
│   │   ├── dossier.py          #     §5.4 annotation packets
│   │   └── inject.py           #     §5.5 synthetic
│   ├── graph/                  # M4  build + weight + load Neo4j
│   ├── retrieval/              # M5  traversal, beam, ranking
│   ├── reasoning/              # M6  LLM layer, schema, grounding check
│   └── evaluation/             # M7  metrics, baselines, ablations
├── notebooks/                  # exploration only, never the pipeline
├── results/                    # versioned metric outputs + figures
└── tests/                      # unit tests for rules and filters
```

**Build order is strict.** Each step is unusable without the previous one:

```
M0 profiling → M1 ingest → M2 baselines → M3 labels → M4 graph
   → M5 retrieval → M6 reasoning → M7 evaluation
```

Do not start M6 (the interesting part) before M3 is frozen. The most common failure mode in projects like this is building the LLM layer first and discovering in Week 9 that there is nothing to evaluate it against.

---

## 10. Ten-Week Plan

25 September → 2 December 2026. Thesis writing runs in parallel from Week 3 — draft the methodology chapter while building, because the implementation details you need are the ones you forget first.

| Week | Dates | Work | Deliverable |
|---|---|---|---|
| **W0** | 25–30 Sep | Supervisor sign-off on this design. Fix proposal references (§12). Start ethics clearance. Reproduce §2 profiling. | Revised proposal · ethics submitted |
| **W1** | 1–7 Oct | M1 ingest all three layers. Impute LaDe year, drop null sign coords, decide cancelled-order handling. M2 baseline engine. | Typed event log · z-score layer |
| **W2** 🚦 | 8–14 Oct | **GATE 1 — does ground truth exist?** M3: symptom definition (§5.1), retail + logistics rules, silver labels at scale. Freeze `thresholds.yaml`. Hand-check 50 cases. | Silver corpus · frozen thresholds · ontology v1 |
| **W3** | 15–21 Oct | M4 graph build, statistical weighting, BH correction, Neo4j load. **Launch gold annotation — runs through W6.** Start methodology chapter. | Weighted graph · annotation live |
| **W4** 🚦 | 22–28 Oct | **GATE 2 — is the true path retrievable?** M5 traversal, beam, ranking. Measure `recall@k`. No LLM yet. | Retrieval engine · recall@k measured |
| **W5** | 29 Oct–4 Nov | M6 LLM layer: structured output, grounding enforcement, abstention, confidence. One case end-to-end. | End-to-end v1 |
| **W6** | 5–11 Nov | M7 harness. Baselines 1–4. Freeze gold set, adjudicate, compute κ. | 4 baselines · gold set + κ · one-command eval |
| **W7** 🚦 | 12–18 Nov | **GATE 3 — do results exist?** Full metric suite, 3 seeds. Ablations. Regime B cross-layer runs. | Results tables with CIs · ablation grid |
| **W8** | 19–25 Nov | Expert plausibility ratings. Failure-mode taxonomy. Figures incl. the real data-flow diagram the proposal referenced but never contained. | Results chapter complete |
| **W9** | 26 Nov–2 Dec | Discussion, limitations, conclusion. Supervisor feedback. Reference audit. Format. Submit. | **Submitted 2 Dec 2026** |

### Gate Fallbacks (Decide On Time, Not Optimistically)

| Gate | If it slips | Action |
|---|---|---|
| W2 | Silver labels unreliable | **Stop.** Nothing downstream is worth doing. Fix the rule. |
| W4 | recall@k too low | Widen beam, raise hop budget, relax `min_weight`. If still poor, reduce to 3-hop chains and say so. |
| W5 | Pipeline not end-to-end | **Drop Regime B entirely.** Single-layer with strong evaluation beats cross-layer with weak evaluation. |
| W7 | Experiments incomplete | Drop ablations before baselines. Comparative results are the thesis; ablations are supporting detail. |

There is no slack after W9. W7–W8 carry the heaviest load. The gates exist so a fallback costs you a chapter section rather than the thesis.

---

## 11. Risk Register

| Risk | Likelihood | Response |
|---|---|---|
| Silver labels disagree with gold | Medium | **This is a result.** Report agreement rate, characterise where the rule breaks, use gold for headline numbers. Never tune the rule to match gold. |
| Gold annotation slow / annotator drops | Medium | Reduce to 100 cases, 2 raters. Report reduced *n* and CI impact as a stated limitation. |
| 15-day LaDe window too short for Granger | **High** | Cap `max_lag=3`. If unstable, use conditional lift only for L2 and state that Granger was infeasible. Honest and defensible. |
| 90-day retail window limits seasonality | High | Restrict to day-of-week effects. Do not claim seasonal findings. |
| Covariates too weak to separate causes (§2.3) | **Confirmed** | Already mitigated: M2 works in deviation-from-own-baseline, never raw values. Verify z-scores separate classes in W2. |
| Path explosion | Medium | Hop budget 5, beam 20, prune below `min_weight`. Report recall@k so pruning cost is visible. |
| LLM fabricates edges | Medium | Grounding check is automated and reported, not assumed. This is a measured outcome, not a failure. |
| Local GPU too weak | High | Use API for headline results; local quantised model becomes an ablation arm. Budget tokens and state cost. |
| Examiner challenges Regime B validity | **High** | Pre-empt it: provenance tags in the graph, labelled tables, explicit statement in Scope and Limitations. Never let Regime B results appear in the abstract as empirical. |
| Reviewer cites LLM causal-reasoning scepticism | High | Cite it yourself first. The architecture assumes the critique is correct (§1). |

---

## 12. Corrections Required in the Submitted Proposal

These are independent of the methodology and should be fixed in Week 0.

### Critical

1. **Remove the four bracketed `[Verify…]` references** — Ghobakhloo et al. (2026), Jingar (2026), Pao et al. (2026), Zhou et al. (2025). They carry your Agentic AI paragraph and your RCA gap, and reviewer notes left in a submitted reference list read as fabricated citations. Highest damage, one hour to fix.
2. **Fix citation integrity both ways.** Eight references are listed but never cited (Ivanov 2026; Jackson et al. 2024; Lin et al. 2025; Ma & Xie 2025; Olan et al. 2024; Sadeghi et al. 2024; Salehi et al. 2026; Zarghami & Dumrak 2024). Evans et al. (2026) is cited twice but absent from the list.
3. **Rewrite §7.2's opening sentence** — it has no main verb. A marker who stops there never reaches your contribution.
4. **Fix §7.4's worked example** — `Service Level → Port Congestion → Delayed Replenishment → Service Level SLA?` starts and ends at service level and ends in a question mark.
5. **Add Table 1 citations.** Nineteen rows with no author/year cannot be mapped to any paper.

### Substantive

6. **Reframe the research gap.** The claim that *no* prior work traces multi-hop disruptions is contradicted by your own Table 1 rows 14 (HEAR) and 15 (Liu et al.). Use the narrower, defensible claim: prior work is confined to single organisations or single verticals, offers no shared benchmark, and does not report explanation faithfulness.
7. **§7.0 says "seven stages" and lists five.** Align with the seven modules in §4 of this document.
8. **Drop SHAP and LIME.** They explain feature attributions of a predictive model; you have graph retrieval plus constrained generation. Use **counterfactual path ablation** — remove an edge, re-run, observe whether the diagnosis changes.
9. **Cut corrective-action generation** (§7.5) or give it a metric and an RQ. In ten weeks, cut it to future work.
10. **PyTorch only** — naming both PyTorch and TensorFlow signals indecision.
11. **VRAM, not disk, is the binding constraint.** "512 GB SSD so LLMs can be run efficiently" reads as a misunderstanding.
12. **Add ethics, data licensing, and a cost estimate.** All three are absent. FreshRetailNet is CC-BY-4.0; confirm LaDe and the supplier KG terms.
13. **Fix §6 Scope self-contradiction** — it excludes physical infrastructure failures, then §7.4 uses port congestion as the worked example.
14. **Correct the F2 definition** — it weights recall twice precision, not "balanced".

### Revised Research Questions

Replace the four in the proposal with these, each tied to a module and answerable with a number:

- **RQ1 (Construction).** To what extent can a temporally- and ontologically-constrained, statistically-weighted causal knowledge graph be constructed from heterogeneous supply chain records, and how far does its structure agree with expert-annotated causal chains?
- **RQ2 (Reasoning).** Does LLM-guided multi-hop traversal over that graph localise root causes and recover full causal paths more accurately than flat-LLM, vector-RAG, statistical, and traversal-only baselines?
- **RQ3 (Faithfulness).** How far are generated explanations grounded in graph evidence — what is the hallucinated-edge rate, how well-calibrated is stated confidence, and does the system abstain correctly when evidence is absent?
- **RQ4 (Generalisation).** Does the framework transfer across supply chain layers — retail replenishment, last-mile logistics, and supplier network — and which components require domain adaptation?

RQ4 converts your literature review's central criticism (that prior work is domain-bound) into something you demonstrate rather than assert, and it is the reason all three datasets stay in the thesis.

---

## Claimed Contributions

1. **A reproducible ground-truth protocol** for multi-hop supply chain RCA — onset-hour attribution for retail, excess-decomposition for logistics, plus blind gold annotation with reported agreement. No accepted benchmark exists; you are proposing one.
2. **A constrained causal graph construction method** under joint temporal, ontological and statistical filters, with the ontology published rather than implied.
3. **A grounded reasoning architecture** with measured hallucination rate, calibration and explicit abstention — designed in response to the LLM causal-reasoning critique rather than in ignorance of it.
4. **A declared-bridge protocol** for evaluating cross-domain causal reasoning when datasets share no keys — with provenance tagging that keeps empirical and semi-synthetic claims separable.

---

## The One Thing That Matters

Build Section 5 first. Everything else in this document is replaceable; the ground truth is not. The onset-hour bimodality measured in §2.3 — 7.8% opening stocked out, a second peak at 16–18 — is a real, derivable, defensible signal sitting in your data right now. That is your benchmark, and a thesis with a benchmark has a spine that holds whatever else you have time to build on it.
