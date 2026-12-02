> ## ⚠️ SUPERSEDED
>
> This document predates decisions **D-003 … D-011** (two evaluation tasks, leakage
> discipline, the 200-case design, near-tie definition, fan-out cap).
>
> **Use `docs/CODING_GUIDE.md` instead.** This file is retained for the dataset
> reasoning in §1–3, which remains valid.

---

# Build Plan — Multi-Hop Root Cause Analysis Framework

## From Three Datasets to a Real, Defensible Thesis System

**Companion to:** `docs/METHODOLOGY.md` (academic framing)
**This document:** the engineering plan — what to build, in what order, with what checks
**Date:** 25 September 2026

---

## Table of Contents

1. [The Core Realisation](#1-the-core-realisation)
2. [Framework Shape: One Engine, Three Domains](#2-framework-shape-one-engine-three-domains)
3. [The Canonical Event Schema](#3-the-canonical-event-schema)
4. [Phase 0 — Environment and Repository](#phase-0--environment-and-repository)
5. [Phase 1 — Ingest](#phase-1--ingest)
6. [Phase 2 — Baseline and Deviation Engine](#phase-2--baseline-and-deviation-engine)
7. [Phase 3 — Symptom Definition](#phase-3--symptom-definition)
8. [Phase 4 — Ground Truth Chains](#phase-4--ground-truth-chains)
9. [Phase 5 — Causal Graph](#phase-5--causal-graph)
10. [Phase 6 — Retrieval Engine](#phase-6--retrieval-engine)
11. [Phase 7 — LLM Reasoning Layer](#phase-7--llm-reasoning-layer)
12. [Phase 8 — Evaluation](#phase-8--evaluation)
13. [Phase 9 — Thesis Assembly](#phase-9--thesis-assembly)
14. [Build Checklist](#14-build-checklist)

---

## 1. The Core Realisation

Your topic proposal gives this motivating example:

> *"a stockout may not be caused only by high demand; it may also be linked to a supplier delay, late shipment, low warehouse inventory, or an earlier planning decision."*

**Every one of those four causes is directly observable in FreshRetailNet, in real data, with no bridging and no synthesis.**

| Topic's phrasing | What it is in the data | How it is detected |
|---|---|---|
| "high demand" | Demand rate surge | `pre_onset_sale_rate` z-score vs that store-product's own baseline |
| "a supplier delay / late shipment" | Replenishment failure **or** late replenishment | `onset_hour == 6`, split by whether stock returns later that day |
| "low warehouse inventory" | Chronic understock | 7-day rolling stockout frequency > 0.5 with no rate surge |
| "an earlier planning decision" | Understated forecast | Censored demand on day *d* → depressed replenishment on *d+1* |

This is the whole thesis in one paragraph. **The topic's own example is answerable on real data inside a single dataset**, and the chain runs 5–6 hops:

```
PrecipitationAnomaly(city, d)
  → DemandRateSurge(store, product, d)
    → EarlyDepletion(store, product, d)
      → ExtendedStockout(store, product, d)
        → CensoredDemand(store, product, d)
          → UnderstatedForecast(store, product, d+1)
            → ReplenishmentFailure(store, product, d+1)
```

That last arrow is a genuine **feedback loop**: a stockout suppresses recorded sales, which depresses the replenishment signal, which causes tomorrow's stockout. It is documented in FreshRetailNet's own design (the dataset exists to study censored demand), and recovering it is a hard multi-hop problem no prior work has benchmarked.

**Lead the thesis with this.** It is real, it is deep, and it delivers exactly what the topic promised.

### What each dataset is actually for

| Layer | Dataset | Role in thesis | Ground truth | Realness |
|---|---|---|---|---|
| **L3 Retail** | FreshRetailNet (4.5M rows, 90d) | **Primary** — headline results, deepest chains | Onset-hour + rate-deviation rule | **Fully real** |
| **L2 Logistics** | LaDe (472k orders, 15d) | **Replication** — same engine, different domain | Excess decomposition (courier / AOI / station) | **Fully real** |
| **L1 Supplier** | Supplier KG (17k edges, 6.5k firms) | **Multi-tier propagation** — deepest topology | Exact graph reachability under injected shock | Real topology, simulated shock |

### What NOT to do

**Do not bridge L1 to L3.** The supplier network is Steel / Automotive / Chemicals / Oil & Gas / Metals & Mining. There is no food, agriculture or FMCG industry in it. Claiming those firms supply a fresh-grocery retailer is indefensible and an examiner will spot it immediately.

Instead, state plainly in Scope: *no public dataset links supplier networks to retail replenishment, so the framework is validated independently on three structurally distinct supply chain networks; end-to-end cross-tier propagation is demonstrated on the supplier network, where multi-tier topology is real.*

That is honest, it is defensible, and it is a stronger claim than a fabricated join.

---

## 2. Framework Shape: One Engine, Three Domains

```
        ┌─────────────────────────────────────────────────┐
        │              ONE REASONING ENGINE               │
        │   graph → retrieve → rank → narrate → abstain   │
        └───────────────────┬─────────────────────────────┘
                            │ operates on canonical events
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
   ┌─────────┐        ┌──────────┐        ┌──────────┐
   │ L3      │        │ L2       │        │ L1       │
   │ Retail  │        │Logistics │        │ Supplier │
   │ 4.5M    │        │ 472k     │        │ 17k      │
   │ 90 days │        │ 15 days  │        │ no time  │
   └─────────┘        └──────────┘        └──────────┘
   onset-hour         excess-decomp       reachability
   ground truth       ground truth        ground truth
```

**The contribution is the engine plus the benchmark**, demonstrated across three domains with three *different* ground-truth derivation strategies. That is a genuinely novel package — nobody has published a multi-domain multi-hop supply chain RCA benchmark.

RQ4 (generalisation) is then answered honestly: *does one engine work across three structurally different supply chain networks, and what had to change?*

---

## 3. The Canonical Event Schema

This is the architectural keystone. Every layer maps into one schema, which is what lets a single engine serve all three.

```python
# src/core/schema.py
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

@dataclass(frozen=True)
class Event:
    event_id:   str            # stable hash: f"{layer}:{type}:{entity}:{ts}"
    layer:      str            # "L1" | "L2" | "L3"
    event_type: str            # "DemandRateSurge", "CourierOverload", ...
    entity_id:  str            # "store=42|product=118", "courier=A31", "firm=Eni SpA"
    timestamp:  datetime | None    # None only for L1 structural nodes
    magnitude:  float          # raw value (hours, minutes, count)
    z_score:    float          # deviation from that entity's OWN baseline
    attributes: dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class CausalEdge:
    edge_id:    str
    source_id:  str            # Event.event_id
    target_id:  str
    edge_type:  str            # from ontology.yaml
    weight:     float          # conditional lift or Granger F
    ci_low:     float
    ci_high:    float
    p_adj:      float          # Benjamini-Hochberg corrected
    n_support:  int            # how many observations back this edge
    provenance: str            # "observed" | "simulated"
    lag:        int = 0        # in the layer's native time unit
```

**Rule: no downstream module ever touches raw dataset columns.** Everything after Phase 1 consumes `Event` and `CausalEdge`. This is what makes the engine domain-general, and it is the single most important design decision in the build.

---

## Phase 0 — Environment and Repository

**Time: half a day. Do it now.**

```bash
cd "C:/Users/Akshat/Downloads/Ruchikka"

python -m venv .venv
.venv/Scripts/activate            # Git Bash on Windows

pip install pandas pyarrow numpy scipy statsmodels networkx \
            neo4j causal-learn pyyaml tqdm matplotlib seaborn \
            scikit-learn pytest anthropic
```

Create the tree:

```
Ruchikka/
├── config/
│   ├── ontology.yaml        # edge type whitelist (the domain prior)
│   ├── thresholds.yaml      # FROZEN after Phase 3 — never tune again
│   └── model.yaml           # pinned model id, seeds, temperature
├── src/
│   ├── core/schema.py       # Event, CausalEdge
│   ├── ingest/              # L1/L2/L3 → Event
│   ├── baselines/           # z-score engine
│   ├── labeling/            # symptom + root cause + chains
│   ├── graph/               # build, weight, Neo4j
│   ├── retrieval/           # traversal + beam
│   ├── reasoning/           # LLM layer
│   └── evaluation/          # metrics, baselines, ablations
├── data/
│   ├── interim/             # Event parquet per layer
│   └── processed/           # labelled cases, chains, graph dumps
├── results/                 # versioned metrics + figures
└── tests/
```

**Neo4j:** install Desktop (free) or run Docker:
```bash
docker run -d --name neo4j -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/thesis2026 neo4j:5
```

---

## Phase 1 — Ingest

**Time: Week 1. Output: `data/interim/events_L{1,2,3}.parquet`**

### 1.1 L3 Retail — the important one

The hourly arrays are the whole value of this dataset. Explode them carefully.

```python
# src/ingest/retail.py
import numpy as np, pyarrow.parquet as pq

WINDOW = slice(6, 23)          # trading hours 06:00-22:00

def extract_day_features(row):
    """One store-product-day → the primitives every later rule needs."""
    sale  = np.asarray(row['hours_sale'], dtype=float)
    stock = np.asarray(row['hours_stock_status'], dtype=np.int8)

    oos = stock[WINDOW]
    has_oos = bool(oos.any())
    onset = int(6 + oos.argmax()) if has_oos else None

    # Sales achieved BEFORE the shelf went empty — the demand-surge signal.
    pre_hours = max((onset or 23) - 6, 1)
    pre_sales = float(sale[6:(onset or 23)].sum())

    return {
        'store_id':   row['store_id'],
        'product_id': row['product_id'],
        'city_id':    row['city_id'],
        'dt':         row['dt'],
        'onset_hour': onset,
        'oos_hours':  int(row['stock_hour6_22_cnt']),
        'pre_sales':  pre_sales,
        'pre_rate':   pre_sales / pre_hours,     # <-- key feature
        'full_sales': float(sale[WINDOW].sum()),
        'discount':   row['discount'],
        'promo':      int(row['discount'] < 1.0 or row['activity_flag'] == 1),
        'holiday':    row['holiday_flag'],
        'precpt':     row['precpt'],
        'temp':       row['avg_temperature'],
    }
```

Process in batches (`pf.iter_batches(batch_size=200_000)`) — never load 4.5M rows with arrays at once.

> **Why `pre_rate` and not `pre_sales`?** A stockout at 10:00 and one at 20:00 have different exposure windows. Rate normalises for that. Measured evidence: late-onset rows average 0.949 in pre-onset sales versus 0.939 for a *full clean day* — nearly equal totals achieved in far fewer hours. **The surge is in the rate, not the total.** Miss this and the model has no signal.

### 1.2 L2 Logistics

```python
# src/ingest/logistics.py
import pandas as pd, numpy as np

def load_lade(path):
    df = pd.read_csv(path, encoding='utf-8-sig')

    # Timestamps carry no year. ds encodes MMDD (318 = Mar 18 ... 401 = Apr 1).
    df['receipt_ts'] = pd.to_datetime('2024-' + df.receipt_time,
                                      format='%Y-%m-%d %H:%M:%S', errors='coerce')
    df['sign_ts']    = pd.to_datetime('2024-' + df.sign_time,
                                      format='%Y-%m-%d %H:%M:%S', errors='coerce')

    df['duration_min'] = (df.sign_ts - df.receipt_ts).dt.total_seconds() / 60

    # 66 rows cross midnight and go negative; 98.5% fall in 0-1440.
    df = df[(df.duration_min >= 0) & (df.duration_min <= 1440)].copy()

    # sign_lng / sign_lat are 100% NULL — drop them, never feature on them.
    df = df.drop(columns=['sign_lng', 'sign_lat'])

    # Only usable distance: pickup POI → courier receipt point.
    df['dist_km'] = haversine(df.poi_lng, df.poi_lat, df.receipt_lng, df.receipt_lat)

    # Load features — the causal factors.
    df['courier_load'] = df.groupby(['ds','delivery_user_id']).order_id.transform('size')
    df['aoi_volume']   = df.groupby(['ds','aoi_id']).order_id.transform('size')
    df['station_load'] = df.groupby(['ds','from_dipan_id']).order_id.transform('size')
    return df
```

### 1.3 L1 Supplier

```python
# src/ingest/supplier.py
import pandas as pd, networkx as nx

def load_supplier_network(path):
    df = pd.read_csv(path, encoding='utf-8-sig')

    # Relationship2/3 are constant; Relationship1 is 99.8% suppliesTo. Keep edge + attrs only.
    G = nx.DiGraph()
    for _, r in df.iterrows():
        G.add_node(r['Supplier'], industry=r['Supplier Industry'], country=r['Supplier Country'])
        G.add_node(r['Customer'], industry=r['Customer Industry'], country=r['Customer Country'])
        G.add_edge(r['Supplier'], r['Customer'], rel=r['Relationship1'])
    return G
    # 6,495 firms · 17,341 edges · 1,154 firms are both supplier and customer
    # 1,117 nodes have >=3-hop downstream reach · contains cycles (handle with visited-set)
```

**Checkpoint before moving on:** row counts match §2 of `METHODOLOGY.md`; no nulls in `pre_rate`, `duration_min`, or firm attributes.

---

## Phase 2 — Baseline and Deviation Engine

**Time: Week 1. This is where most projects silently fail.**

Measured fact from the audit: `discount` averages 0.911 for supply failures, 0.911 for demand-driven stockouts, 0.916 for clean days. **Raw covariates carry almost no discriminative signal.** Everything must be expressed as deviation from an entity's own history.

```python
# src/baselines/deviation.py
import numpy as np

def add_entity_baselines(df, entity_cols, value_col, time_col='dt', min_obs=10):
    """Z-score a value against that entity's OWN distribution, split by day-of-week.

    90 days of retail data supports day-of-week effects but NOT seasonality.
    15 days of logistics data supports neither — use entity-only baselines there.
    """
    df = df.copy()
    df['dow'] = df[time_col].dt.dayofweek
    grp = df.groupby(entity_cols + ['dow'])[value_col]

    mu, sd, n = grp.transform('mean'), grp.transform('std'), grp.transform('size')

    # Fall back to entity-level when a dow cell is too thin.
    thin = n < min_obs
    if thin.any():
        g2 = df.groupby(entity_cols)[value_col]
        mu = mu.where(~thin, g2.transform('mean'))
        sd = sd.where(~thin, g2.transform('std'))

    df[f'{value_col}_z'] = (df[value_col] - mu) / sd.replace(0, np.nan)
    df[f'{value_col}_z'] = df[f'{value_col}_z'].fillna(0.0)
    return df
```

Apply:

| Layer | Entity | Value |
|---|---|---|
| L3 | `[store_id, product_id]` | `pre_rate`, `oos_hours` |
| L3 | `[city_id]` | `precpt`, `temp` |
| L2 | `[delivery_user_id]` | `courier_load` |
| L2 | `[aoi_id]` | `aoi_volume` |
| L2 | `[from_dipan_id]` | `station_load`, `duration_min` |

**Validation gate — run this before Phase 3:**

```python
# Do z-scores separate classes where raw values did not?
for cls in ['REPLENISHMENT_FAILURE', 'DEMAND_SURGE_PROMO', 'CLEAN']:
    print(cls, df[df.label == cls].pre_rate_z.mean().round(3))
# Expect clear separation. If the means are still within ~0.2 of each
# other, the baseline grouping is wrong — fix it HERE, not later.
```

---

## Phase 3 — Symptom Definition

**Time: Week 2, first half. Gate 1.**

44.3% of store-product-days have a stockout. Selling out is *routine* in fresh grocery. If you call that a disruption you have labelled half your dataset as disrupted and the thesis is meaningless.

A disruption is a stockout that is anomalous **for that specific store-product**:

```python
# src/labeling/symptom.py
def flag_disruptions(df, pct=0.90, floor_hours=3):
    """Disruption-grade stockout: exceeds the series' own p90 AND >= floor hours."""
    p = (df.groupby(['store_id','product_id'])['oos_hours']
           .transform(lambda s: s.quantile(pct)))
    df['is_disruption'] = (df.oos_hours > p) & (df.oos_hours >= floor_hours)
    return df
```

Expected yield: **5–8%** of rows, not 44.3%.

> **Freeze `config/thresholds.yaml` at the end of this phase and never touch it again.** Tuning thresholds after seeing model results is the most common form of accidental cheating in projects like this, and it invalidates every number downstream.

```yaml
# config/thresholds.yaml  — PRE-REGISTERED, FROZEN 2026-09-25
# Selected by sensitivity analysis over 12 configurations against
# criteria declared in advance. See config/thresholds.yaml for full record.
retail:
  disruption_percentile: 0.90    # -> 351,739 cases = 7.82% of rows
  disruption_floor_hours: 3
  surge_z: 1.0                   # one SD above the series' own mean
  weather_z: 1.0
  chronic_freq_7d: 0.3           # out of stock >2 of the last 7 days
logistics:
  delay_percentile: 0.90
  factor_z: 1.5
supplier:
  shock_magnitude: 1.0
  max_tiers: 4
```

---

## Phase 4 — Ground Truth Chains

**Time: Week 2, second half. This is the thesis spine.**

### 4.1 L3 Retail — onset-hour attribution

```python
# src/labeling/retail_rules.py
def label_retail(r, th):
    """Assign a root cause AND the full causal chain to one disruption case.

    NOTE: the opens-empty case splits in two. Validation on all 4.5M rows
    found that 35.7% of stores opening without stock are restocked later
    that day -- a LATE delivery, not a missing one. These are operationally
    different failures and must not share a label.
    """
    if r.onset_hour == 6:
        if r.midday_restock:                      # 17,228 cases (4.90%)
            return 'LATE_REPLENISHMENT', [
                'LateReplenishment', 'OpenStockout', 'ExtendedStockout']
        return 'REPLENISHMENT_FAILURE', [         # 82,683 cases (23.51%)
            'ReplenishmentFailure', 'OpenStockout', 'ExtendedStockout']

    surge = r.pre_rate_z > th['surge_z']

    if surge and r.precpt_z > th['weather_z']:
        return 'DEMAND_SURGE_WEATHER', [
            'PrecipitationAnomaly', 'DemandRateSurge',
            'EarlyDepletion', 'ExtendedStockout']

    if surge and r.promo:
        return 'DEMAND_SURGE_PROMO', [
            'PromoEvent', 'DemandRateSurge',
            'EarlyDepletion', 'ExtendedStockout']

    if surge:
        return 'DEMAND_SURGE_UNEXPLAINED', [
            'DemandRateSurge', 'EarlyDepletion', 'ExtendedStockout']

    if r.oos_freq_7d > th['chronic_freq_7d']:
        return 'CHRONIC_UNDERSTOCK', [           # 71,308 cases (20.27%)
            'ChronicUnderstock', 'ExtendedStockout']

    return 'AMBIGUOUS', []          # 41,400 cases (11.77%) -> abstention set
```

**Do not force every case into a label.** `AMBIGUOUS` cases become the positive set for abstention evaluation in Phase 8 — a capability almost nobody in this literature reports.

### 4.2 The feedback chain — your headline result

```python
# src/labeling/feedback.py
def detect_censored_feedback(df, th):
    """Find the loop: stockout -> censored demand -> understated
    replenishment -> stockout again the next day.

    This is the deepest REAL chain in the data and the strongest
    single result the thesis can report.
    """
    df = df.sort_values(['store_id','product_id','dt'])
    g  = df.groupby(['store_id','product_id'])

    df['prev_oos']     = g.oos_hours.shift(1)
    # Deliberately stricter than attribution surge_z (1.0): the feedback
    # detector targets a severe, unambiguous suppression pattern.
    df['prev_censored'] = g.pre_rate_z.shift(1) > th['feedback_prev_rate_z']

    df['is_feedback'] = (
        (df.prev_oos >= 4) &                 # yesterday genuinely ran out
        (df.prev_censored) &                 # demand was suppressed, not just low
        (df.onset_hour == 6) &               # today opened empty
        (df.is_disruption)
    )
    return df
```

Chain produced (6 hops, entirely real):

```
DemandRateSurge(d-1) → EarlyDepletion(d-1) → ExtendedStockout(d-1)
  → CensoredDemand(d-1) → UnderstatedForecast(d) → ReplenishmentFailure(d)
```

### 4.3 L2 Logistics — excess decomposition

```python
# src/labeling/logistics_rules.py
FACTORS = {
    'COURIER_OVERLOAD': 'courier_load_z',
    'AOI_CONGESTION':   'aoi_volume_z',
    'STATION_BACKLOG':  'station_load_z',
}

def label_logistics(r, th):
    scores = {k: getattr(r, v) for k, v in FACTORS.items()}
    top, val = max(scores.items(), key=lambda kv: kv[1])

    if val > th['factor_z']:
        return top, [top, 'DwellTimeIncrease', 'LateSignOff']
    if r.dist_km_z > th['factor_z']:
        return 'LONG_DISTANCE', ['LongDistance', 'LateSignOff']
    return 'AMBIGUOUS', []
```

### 4.4 L1 Supplier — exact reachability

The topology is real; only the shock is injected. The ground truth is then **computed, not guessed** — it is the actual path through the real network.

```python
# src/labeling/supplier_sim.py
import networkx as nx

def propagate(G, origin, max_tiers=4, decay=0.6):
    """Cascade a shock downstream over REAL supplier topology.

    Ground truth = the exact path each affected firm was reached by.
    Cycles exist in this graph, so track visited nodes.
    """
    impact, paths = {origin: 1.0}, {origin: [origin]}
    frontier = [origin]

    for _ in range(max_tiers):
        nxt = []
        for u in frontier:
            for v in G.successors(u):
                mag = impact[u] * decay
                if mag > 0.05 and mag > impact.get(v, 0):
                    impact[v], paths[v] = mag, paths[u] + [v]
                    nxt.append(v)
        frontier = nxt
    return impact, paths
```

Choose origins from the 1,117 firms with ≥3-hop downstream reach so chains are genuinely deep.

### 4.5 Gold set — blind human annotation

| Parameter | Value |
|---|---|
| Size | 150–200 cases (100 floor) |
| Stratified by | layer × root-cause class × chain length |
| Annotators | 2 independent (3 preferred) |
| Blinding | **raw evidence only** — no model output, no silver label |
| Agreement | Cohen's / Fleiss' κ, reported |
| Adjudication | third party resolves disagreements |

```python
# src/labeling/dossier.py
def build_dossier(case):
    """One page of raw evidence. NO labels, NO model output."""
    return {
        'case_id': case.case_id,
        'hourly_sales':  case.hours_sale,          # raw 24 values
        'hourly_stock':  case.hours_stock_status,  # raw 24 values
        'own_baseline':  case.baseline_profile,    # this series' normal day
        'peer_same_day': case.peer_profile,        # other stores, same product/day
        'weather':       {'precpt': case.precpt, 'temp': case.temp},
        'promo':         {'discount': case.discount, 'activity': case.activity_flag},
        'prior_7_days':  case.history,
    }
```

**Launch annotation in Week 3.** It runs in the background for four weeks. Starting it late is the single most common way projects like this fail.

---

## Phase 5 — Causal Graph

**Time: Week 3. Output: Neo4j populated, every edge weighted and provenance-tagged.**

Three filters, applied strictly in order. Filter 1 is free and does more work than the other two combined.

```python
# src/graph/build.py
from statsmodels.stats.multitest import multipletests

def build_graph(events, ontology, alpha=0.05):
    # --- Filter 1: temporal precedence (free, kills most spurious pairs) ---
    cands = [(a, b) for a, b in candidate_pairs(events)
             if a.timestamp is None or a.timestamp < b.timestamp]

    # --- Filter 2: ontological admissibility (declared domain prior) ---
    cands = [(a, b) for a, b in cands
             if ontology.allows(a.event_type, b.event_type)]

    # --- Filter 3: statistical weighting, stratified on confounders ---
    edges, pvals = [], []
    for a, b in cands:
        lift, ci, p, n = conditional_lift(
            a, b, events, strata=['city_id', 'dow', 'category_l1'])
        edges.append(CausalEdge(
            edge_id=f'e_{len(edges)}', source_id=a.event_id, target_id=b.event_id,
            edge_type=ontology.edge_type(a, b), weight=lift,
            ci_low=ci[0], ci_high=ci[1], p_adj=1.0, n_support=n,
            provenance='observed'))
        pvals.append(p)

    # You are running thousands of tests. Correct for it and SAY you did.
    keep, p_adj, _, _ = multipletests(pvals, alpha=alpha, method='fdr_bh')
    return [e._replace(p_adj=p) for e, p, k in zip(edges, p_adj, keep) if k]
```

**Granger where real series exist:**

| Layer | Series length | `max_lag` | Note |
|---|---|---|---|
| L3 | 90 days | 7 | day-of-week effects only, no seasonality |
| L2 | **15 days** | 3 | marginal — if unstable, drop Granger for L2 and use lift only. Report this. |
| L1 | no time | — | not applicable |

**Optional, high value — structure validation:**

```python
from causallearn.search.ConstraintBased.PC import pc
cg = pc(data, alpha=0.05, background_knowledge=bk_from_ontology())
# Disagreements between the learned skeleton and your declared ontology
# are FINDINGS, not failures. An edge the data insists on that you
# forbade is one of the most interesting things you can report.
```

---

## Phase 6 — Retrieval Engine

**Time: Week 4. Gate 2. No LLM in this phase.**

```python
# src/retrieval/traverse.py
def retrieve_paths(graph, symptom, max_hops=5, beam=20, min_weight=0.1):
    """Backward enumeration from an observed symptom to candidate root causes."""
    frontier, complete = [(symptom, [], 1.0)], []

    for _ in range(max_hops):
        scored = []
        for node, path, score in frontier:
            for e in graph.incoming(node, min_weight=min_weight):
                src = graph.node(e.source_id)
                if src.timestamp and node.timestamp and src.timestamp >= node.timestamp:
                    continue                                  # precedence
                if src.event_id in {s.event_id for s, _ in path}:
                    continue                                  # cycle guard (L1 needs this)
                cand = (src, path + [e], score * e.weight)
                scored.append(cand)
                if graph.is_root_candidate(src):
                    complete.append(cand)
        frontier = sorted(scored, key=lambda x: -x[2])[:beam]

    return sorted(complete, key=lambda x: -x[2])
```

### The Week 4 gate — measure this before writing any prompt

```python
def recall_at_k(cases, k=10):
    """Is the TRUE path even in the retrieved set?
    If not, no prompt engineering on earth will recover it."""
    hits = sum(1 for c in cases
               if any(paths_match(p, c.gold_path)
                      for p, _ in retrieve_paths(graph, c.symptom)[:k]))
    return hits / len(cases)
```

| recall@10 | Verdict |
|---|---|
| > 0.80 | Proceed to Phase 7 |
| 0.50–0.80 | Widen `beam`, raise `max_hops`, lower `min_weight`, retry |
| < 0.50 | **Stop.** The graph is wrong. Return to Phase 5. |

---

## Phase 7 — LLM Reasoning Layer

**Time: Week 5. The model gets three jobs and no others.**

The architecture assumes the critique that LLMs do not perform causal inference is **correct**. Structure comes from Phases 5–6. The model only ranks, narrates and abstains.

```python
# src/reasoning/prompt.py
SYSTEM = """You are a supply chain root cause analyst.

You will receive an observed symptom and a set of candidate causal paths
retrieved from a validated causal graph. Each path step carries an edge_id,
a statistical weight and a confidence interval.

Your tasks:
1. Select the single most plausible path, or abstain.
2. Explain it in plain business language.
3. Cite the edge_id supporting every claim you make.

Hard rules:
- Use ONLY the supplied edges. Never invent a relationship.
- If no path is adequately supported, return verdict="insufficient_evidence".
- Prefer the path with stronger statistical support over the more narratively
  satisfying one. A larger absolute magnitude is not evidence; deviation from
  the entity's own baseline is.

Return JSON matching the supplied schema exactly."""
```

```python
# src/reasoning/schema.py
OUTPUT_SCHEMA = {
  "verdict": "diagnosis | insufficient_evidence",
  "root_cause": {"node_id": "str", "label": "str"},
  "path": [{"edge_id": "str", "from": "str", "to": "str", "claim": "str"}],
  "narrative": "str",
  "confidence": "float 0-1",
  "evidence_refs": ["edge_id"]
}
```

**Automated grounding check — your headline safety metric:**

```python
# src/reasoning/grounding.py
def grounding_rate(output, graph):
    """Fraction of cited edges that actually exist. Fabrication is
    mechanically detectable because every claim must carry an edge_id."""
    refs = output.get('evidence_refs', [])
    if not refs:
        return 1.0 if output['verdict'] == 'insufficient_evidence' else 0.0
    real = sum(1 for r in refs if r in graph.edge_ids)
    return real / len(refs)
```

**Configuration discipline:**

- Pin the exact model version in `config/model.yaml`. "A GPT-class model" is not reproducible.
- **Three seeds per condition.** A single-run LLM number is not evidence.
- Budget 4–6M tokens. State the cost in the thesis — the submitted proposal has no budget line at all.
- An RTX 3060 (8 GB VRAM) runs a quantised 7–8B model, which is exactly where multi-hop reasoning degrades. Use an API model for headline results and keep the local model as an **ablation arm** — "does a small local model suffice?" is a good question to answer with data.

---

## Phase 8 — Evaluation

**Time: Weeks 6–7. Gate 3.**

### Metrics

| Metric | Tier |
|---|---|
| Localisation acc@1 / acc@3 | Gold, Silver |
| Path precision / recall / F1 / **F2** | Gold, Silver |
| Exact path match | Gold |
| Directional accuracy | Gold |
| Hop completeness | Gold |
| **Grounding rate** (hallucinated-edge rate) | All |
| Abstention P / R | AMBIGUOUS cases |
| Calibration (ECE) | Gold |
| Retrieval recall@k | Gold, Silver |
| Expert rating 1–5 (κ reported) | Gold sample |
| Latency / token cost | All |

> F2 weights **recall twice as heavily as precision**. The submitted proposal defines it as "balanced" — correct that.

### Baselines — each removes exactly one component

| Baseline | Answers |
|---|---|
| Flat LLM (raw records, no graph) | Does the graph earn its place? |
| Naive vector RAG (chunk, embed, top-k) | Does structure beat similarity? |
| Statistical only (highest-lift / decision tree) | Does the LLM earn its place? |
| Traversal only (max-weight path, no LLM) | Does reasoning beat mechanical traversal? |
| Process-mining RCA *(optional)* | Do you beat the established discipline? |

### Ablations (separate table)

`max_hops` 1–5 · temporal filter off · ontology off · statistical weights off · abstention off · beam width · local vs API model · L3 vs L2 vs L1.

### Reporting discipline

Fix test-set size in advance. Bootstrap CIs (gold *n* is small). Three seeds, report variance. Never a bare point estimate.

---

## Phase 9 — Thesis Assembly

**Weeks 8–9.**

| Chapter | Source |
|---|---|
| Methodology | `docs/METHODOLOGY.md` §4–7 |
| Dataset audit | `docs/METHODOLOGY.md` §2 — real measured numbers, a genuine strength |
| Benchmark construction | Phases 3–4 — **your strongest contribution** |
| Results | Phase 8 tables with CIs |
| Error analysis | Failure-mode taxonomy: which chains fail, and is the failure systematic? |
| Limitations | 90d / 15d windows · no cross-layer join · L1 shock simulated |

**Figures to produce** (the proposal referenced Figure 1 but never contained it):

1. Data-flow diagram — three datasets → canonical events → graph → retrieval → LLM → diagnosis
2. Stockout onset-hour histogram with the bimodal split annotated (7.8% at hour 6; peak at 16–18)
3. Worked example of the 6-hop censored-demand feedback loop
4. Metric comparison across the four baselines
5. Calibration plot (confidence vs accuracy)

---

## 14. Build Checklist

| # | Task | Week | Gate | Done |
|---|---|---|---|---|
| 0 | Environment, repo tree, Neo4j running | W0 | | ☐ |
| 1 | Delete the four `[Verify…]` references from the proposal | W0 | | ☐ |
| 2 | Start ethics clearance (external annotators) | W0 | | ☐ |
| 3 | `src/ingest/` — all three layers → Event parquet | W1 | | ☐ |
| 4 | `src/baselines/` — z-scores; **verify class separation** | W1 | | ☐ |
| 5 | Symptom definition; freeze `thresholds.yaml` | W2 | 🚦 **G1** | ☐ |
| 6 | Retail + logistics rules; silver labels at scale | W2 | 🚦 **G1** | ☐ |
| 7 | Hand-check 50 silver labels by eye | W2 | 🚦 **G1** | ☐ |
| 8 | Feedback-loop detector (headline chain) | W2 | | ☐ |
| 9 | Graph build, weighting, BH correction, Neo4j load | W3 | | ☐ |
| 10 | **Launch gold annotation** (runs W3→W6) | W3 | | ☐ |
| 11 | Start methodology chapter | W3 | | ☐ |
| 12 | Retrieval engine; measure **recall@k** | W4 | 🚦 **G2** | ☐ |
| 13 | LLM layer: schema, grounding, abstention | W5 | | ☐ |
| 14 | Baselines 1–4 | W6 | | ☐ |
| 15 | Freeze gold set, adjudicate, compute κ | W6 | | ☐ |
| 16 | Full experiments, 3 seeds, ablations | W7 | 🚦 **G3** | ☐ |
| 17 | Expert ratings, error taxonomy, figures | W8 | | ☐ |
| 18 | Discussion, limitations, reference audit, submit | W9 | | ☐ |

### Gate fallbacks — decide on time, not optimistically

| Gate | If it fails | Do this |
|---|---|---|
| **G1** W2 | Silver labels unreliable | **Stop and fix.** Nothing downstream is worth doing. |
| **G2** W4 | recall@k < 0.5 | Widen beam / hops / lower min_weight. Still failing → drop to 3-hop chains, say so. |
| **G3** W7 | Experiments incomplete | Drop ablations before baselines. Drop L1 before L2. **Never drop L3.** |

---

## The Order That Matters

Build **Phase 4 first among the hard parts**. Everything else is replaceable; the ground truth is not.

The onset-hour bimodality — 7.8% of stockouts present at opening, a second peak at 16:00–18:00 — is a real, derivable, defensible causal signal sitting in your data right now. It answers the exact example your topic proposal opens with, using nothing but real observations.

A thesis with a benchmark has a spine. Build the spine, then hang as much of the framework on it as ten weeks allow.
