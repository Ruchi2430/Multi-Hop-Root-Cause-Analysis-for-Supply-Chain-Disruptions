# End-to-End Coding Guide

## Multi-Hop Root Cause Analysis for Supply Chain Disruptions

**Supersedes:** `BUILD_PLAN.md` (written before decisions D-003 … D-011)
**Governed by:** `docs/DECISION_LOG.md` — all parameters frozen 25 September 2026
**Read with:** `docs/THESIS_FRAMEWORK.md` (what) · this document (how)

---

## Contents

**Part 1 — Foundations**
[1. Environment](#1-environment--dependencies) · [2. Repository](#2-repository-structure) · [3. Configs](#3-config-inventory) · [4. Data contracts](#4-data-contracts) · [5. Standards](#5-coding-standards)

**Part 2 — Architecture & Pipeline**
[6. Architecture](#6-architecture) · [7. M1 Ingest](#7-m1--ingest) · [8. M2 Baselines](#8-m2--baseline-engine) · [9. M3 Labelling](#9-m3--symptom--labelling) · [10. M4 Chains](#10-m4--chain-builder) · [11. M5 Sampling](#11-m5--gold-sampling) · [12. M6 Annotation](#12-m6--annotation-tooling) · [13. M7 Graph](#13-m7--graph-builder) · [14. M8 Retrieval](#14-m8--retrieval) · [15. M9 LLM](#15-m9--llm-layer) · [16. M10 Evaluation](#16-m10--evaluation-harness) · [17. M11 Runner](#17-m11--experiment-runner) · [18. M12 Statistics](#18-m12--statistics--reporting)

**Part 3 — Experiments**
[19. Registry](#19-experiment-registry) · [20. Run order](#20-run-order--dependencies) · [21. Budget](#21-cost--time-budget) · [22. Checkpointing](#22-checkpoint--resume)

**Part 4 — Quality Gates**
[23. Leakage assertions](#23-automated-leakage-assertions) · [24. Tests](#24-unit-test-inventory) · [25. Gates](#25-validation-gates) · [26. Reproducibility](#26-reproducibility-checklist)

**Part 5 — Outputs**
[27. Result schema](#27-result-schema) · [28. Figures](#28-figure-generation) · [29. Chapter mapping](#29-thesis-chapter-mapping)

---

# Part 1 — Foundations

## 1. Environment & Dependencies

```bash
cd "C:/Users/Akshat/Downloads/Ruchikka"
python -m venv .venv
.venv/Scripts/activate          # Git Bash on Windows
pip install -r requirements.txt
```

**`requirements.txt`** — pin everything; unpinned versions break reproducibility.

```
pandas==2.2.2
pyarrow==17.0.0
numpy==1.26.4
scipy==1.13.1
statsmodels==0.14.2
scikit-learn==1.5.1
networkx==3.3
neo4j==5.23.1
causal-learn==0.1.3.8
sentence-transformers==3.0.1     # EXP-02 baseline only
faiss-cpu==1.8.0                 # EXP-02 baseline only
anthropic==0.34.2
pyyaml==6.0.2
tqdm==4.66.5
matplotlib==3.9.2
seaborn==0.13.2
pytest==8.3.2
python-dotenv==1.0.1
```

**Neo4j:**
```bash
docker run -d --name neo4j -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/thesis2026 \
  -e NEO4J_server_memory_heap_max__size=4G neo4j:5
```

**`.env`** — never committed:
```
ANTHROPIC_API_KEY=...
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=thesis2026
```

---

## 2. Repository Structure

```
Ruchikka/
├── config/
│   ├── thresholds.yaml          # 🔒 FROZEN — never edit
│   ├── ontology.yaml            # edge type whitelist
│   ├── model.yaml               # pinned model id, temperature, seeds
│   ├── paths.yaml               # all file locations
│   └── experiments/             # one yaml per run
│       ├── exp_00.yaml … exp_08.yaml
│       └── abl_01.yaml … abl_09.yaml
│
├── data/
│   ├── raw/                     # NEVER modified — symlink to datasets/
│   ├── interim/                 # events_L1.parquet, events_L2.parquet, events_L3.parquet
│   ├── processed/               # labelled.parquet, chains.parquet, gold_200.parquet
│   └── annotation/              # dossiers/, responses/, adjudicated.csv
│
├── src/
│   ├── core/
│   │   ├── schema.py            # Event, CausalEdge, Chain
│   │   ├── config.py            # typed config loader
│   │   └── assertions.py        # leakage guards  ← §23
│   ├── ingest/                  # M1
│   ├── baselines/               # M2
│   ├── labeling/                # M3, M4, M5
│   ├── annotation/              # M6
│   ├── graph/                   # M7
│   ├── retrieval/               # M8
│   ├── reasoning/               # M9
│   ├── evaluation/              # M10
│   ├── runner/                  # M11
│   └── reporting/               # M12
│
├── results/
│   ├── raw/                     # one parquet per run per seed
│   ├── metrics/                 # aggregated
│   ├── tables/                  # markdown + latex
│   └── figures/
│
├── tests/
├── logs/
└── docs/
```

**Rules.** `data/raw/` is read-only. `notebooks/` may explore but never appears in the pipeline. Nothing is hard-coded outside `config/`.

---

## 3. Config Inventory

| File | Holds | Mutable? |
|---|---|---|
| `thresholds.yaml` | Attribution thresholds, task corpora, floors, gold strata, leakage rules | 🔒 **Frozen** |
| `ontology.yaml` | Permitted and forbidden edge types | 🔒 Frozen after W3 |
| `model.yaml` | Model id, temperature, max tokens, seeds, retry policy | 🔒 Frozen after W5 |
| `paths.yaml` | All input/output locations | Mutable |
| `experiments/*.yaml` | One per run — which components enabled | Add new, never edit existing |

**`config/model.yaml`:**
```yaml
provider: anthropic
model: openai/gpt-oss-20b           # pin exactly; record in every result row
temperature: 0.0
max_tokens: 1500
seeds: [42, 43, 44]
retry:
  attempts: 4
  backoff_base_s: 2
  retryable: [429, 500, 502, 503, 529]
local_ablation:
  model: openai/gpt-oss-120b
  used_by: ABL-08
```

---

## 4. Data Contracts

**Rule: no module after M1 touches a raw dataset column.** This is what lets one engine serve three domains.

```python
# src/core/schema.py
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

@dataclass(frozen=True)
class Event:
    event_id:   str              # f"{layer}:{type}:{entity}:{ts:%Y%m%d%H}"
    layer:      str              # "L1" | "L2" | "L3"
    event_type: str              # "DemandRateSurge", "CourierOverload", ...
    entity_id:  str              # "store=42|product=118"
    timestamp:  datetime | None  # None only for L1 structural nodes
    magnitude:  float            # raw value (hours, minutes, count)
    z_score:    float            # deviation from that entity's OWN baseline
    attributes: dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class CausalEdge:
    edge_id:    str
    source_id:  str
    target_id:  str
    edge_type:  str
    weight:     float            # conditional lift
    ci_low:     float
    ci_high:    float
    p_adj:      float            # Benjamini-Hochberg corrected
    n_support:  int
    provenance: str              # "observed" | "simulated"
    lag:        int = 0

@dataclass(frozen=True)
class Chain:
    case_id:    str
    root_cause: str              # one of the 7 classes
    nodes:      list[str]        # ordered event_ids, trigger -> symptom
    hops:       int              # len(nodes) - 1
    task:       str              # "A" or "AB"
```

---

## 5. Coding Standards

- **Every threshold read from config.** A literal `1.5` anywhere in `src/` is a bug.
- Type hints on all public functions; docstring stating purpose, params, returns.
- Functions under ~50 lines; no duplicated logic between modules.
- Every result row records: `git_commit`, `config_hash`, `model_version`, `seed`, `timestamp`.
- **No silent exception handling.** Log and re-raise, or fail.

```python
# src/core/config.py
import hashlib, yaml
from pathlib import Path

def load(name: str) -> dict:
    p = Path("config") / f"{name}.yaml"
    return yaml.safe_load(p.read_text(encoding="utf-8"))

def config_hash(*names: str) -> str:
    """Hash of all configs used — stamped into every result row."""
    blob = "".join((Path("config")/f"{n}.yaml").read_text(encoding="utf-8")
                   for n in sorted(names))
    return hashlib.sha256(blob.encode()).hexdigest()[:12]
```

---

# Part 2 — Architecture & Pipeline

## 6. Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│  RAW DATA                                                            │
│  L3 FreshRetailNet 4.5M  │  L2 LaDe 472K  │  L1 Supplier KG 17K      │
└────────────────────────────────┬─────────────────────────────────────┘
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│  M1 INGEST            → Event parquet (one schema, three layers)     │
│  M2 BASELINES         → z-scores, fit_mask enforced         [D-005]  │
│  M3 LABELLING         → 7 classes, frozen thresholds   [D-001,D-002] │
│  M4 CHAINS            → ordered nodes + hop count           [D-003]  │
│  M5 SAMPLING          → gold 200, class x depth      [D-007,D-010]   │
│  M6 ANNOTATION        → dossiers, kappa, adjudication       [D-009]  │
└────────────────────────────────┬─────────────────────────────────────┘
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│  M7 GRAPH BUILDER                                                    │
│    filter 1  temporal precedence   (free, removes most spurious)     │
│    filter 2  ontological whitelist (declared domain prior)           │
│    filter 3  conditional lift + Granger + Benjamini-Hochberg         │
│                          ↓ Neo4j                                     │
└────────────────────────────────┬─────────────────────────────────────┘
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│  M8 RETRIEVAL   backward beam search, cycle guard, fan-out 50 [D-011]│
│                 → recall@k measured BEFORE any LLM                   │
└────────────────────────────────┬─────────────────────────────────────┘
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│  M9 LLM LAYER   rank · explain (edge-cited) · abstain                │
│                 → grounding check is automatic                       │
└────────────────────────────────┬─────────────────────────────────────┘
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│  M10 EVALUATION   Task A (200) + Task B (125), depth-banded,         │
│                   near-tie subset                           [D-006]  │
│  M11 RUNNER       18 runs x 3 seeds, checkpointed                    │
│  M12 STATISTICS   paired tests, bootstrap CIs, tables, figures       │
└──────────────────────────────────────────────────────────────────────┘
```

**Design invariant.** Everything above M9 is deterministic and auditable. The language model never establishes causation — it ranks, narrates and abstains over structure produced by M7.

---

## 7. M1 — Ingest

**In:** raw files · **Out:** `data/interim/events_L{1,2,3}.parquet`

```python
# src/ingest/retail.py
import numpy as np, pyarrow.parquet as pq, pandas as pd

OPEN_H, CLOSE_H = 6, 23
HOURS = np.arange(24)

def extract_batch(batch) -> pd.DataFrame:
    df = batch.to_pandas()
    stock = np.stack(df.hours_stock_status.map(lambda x: np.asarray(x, np.int8)).values)
    sale  = np.stack(df.hours_sale.map(lambda x: np.asarray(x, np.float32)).values)

    win     = stock[:, OPEN_H:CLOSE_H]
    has_oos = win.any(axis=1)
    onset   = np.where(has_oos, OPEN_H + win.argmax(axis=1), CLOSE_H)

    # Stock returning mid-day -> a LATE delivery, not a missing one [D-002]
    back = (stock[:, OPEN_H:CLOSE_H-1] == 1) & (stock[:, OPEN_H+1:CLOSE_H] == 0)

    # Sales achieved before the shelf emptied -- vectorised
    mask      = (HOURS[None,:] >= OPEN_H) & (HOURS[None,:] < onset[:,None])
    pre_sales = (sale * mask).sum(axis=1)

    return pd.DataFrame({
        'store_id': df.store_id.values.astype(np.int32),
        'product_id': df.product_id.values.astype(np.int32),
        'city_id': df.city_id.values.astype(np.int16),
        'dt': pd.to_datetime(df.dt.values),
        'onset': onset.astype(np.int8),
        'oos_hours': df.stock_hour6_22_cnt.values.astype(np.int8),
        'has_oos': has_oos,
        'midday_restock': back.any(axis=1),
        'pre_rate': (pre_sales / np.maximum(onset - OPEN_H, 1)).astype(np.float32),
        'discount': df.discount.values.astype(np.float32),
        'activity_flag': df.activity_flag.values.astype(np.int8),
        'precpt': df.precpt.values.astype(np.float32),
    })

def run(src: str, dst: str, batch_size: int = 250_000) -> None:
    pf = pq.ParquetFile(src)
    parts = [extract_batch(b) for b in pf.iter_batches(
        batch_size=batch_size, columns=RETAIL_COLS)]
    pd.concat(parts, ignore_index=True).to_parquet(dst, index=False)
```

> **Why `pre_rate` and never `pre_sales`.** Measured: late-onset stockouts average 0.949 in pre-onset sales against 0.939 for a *full clean day* — near-identical totals achieved in far fewer hours. **The surge is in the rate.** Using totals destroys the signal.

**L2 (LaDe):** impute year 2024, drop `sign_lng`/`sign_lat` (100% null), keep durations in 0–1440 min (98.5%), derive `courier_load`, `aoi_volume`, `station_load`.

**L1 (Supplier):** build `networkx.DiGraph` from Supplier→Customer. Graph contains cycles — every traversal needs a visited-set.

**Checkpoint:** row counts match `THESIS_FRAMEWORK.md` §7.1; zero nulls in `pre_rate`, `onset`, `dt`.

---

## 8. M2 — Baseline Engine

**The most failure-prone module.** Measured fact: discount means are 0.911 / 0.911 / 0.916 across supply failures, demand-driven stockouts and clean days. **Raw covariates carry no discriminative signal.** Everything must be deviation from an entity's own history.

```python
# src/baselines/deviation.py
import numpy as np, pandas as pd
from src.core.assertions import assert_fit_mask_valid

def add_entity_baseline(df: pd.DataFrame, entity_cols: list[str], value_col: str,
                        fit_mask: pd.Series, *, use_dow: bool = True,
                        min_obs: int = 10) -> pd.DataFrame:
    """Z-score `value_col` against that entity's OWN distribution.

    Statistics are fitted ONLY on rows where fit_mask is True, then applied
    to all rows. There is deliberately no default -- see D-005.
    """
    assert_fit_mask_valid(df, fit_mask)          # §23 -- fails loudly

    df  = df.copy()
    fit = df[fit_mask]
    keys = entity_cols + (['dow'] if use_dow else [])
    if use_dow:
        df['dow'] = df.dt.dt.dayofweek
        fit = fit.assign(dow=fit.dt.dt.dayofweek)

    stats = fit.groupby(keys)[value_col].agg(['mean', 'std', 'size'])
    merged = df.merge(stats, left_on=keys, right_index=True, how='left')

    # Fall back to entity-level where a day-of-week cell is too thin
    thin = merged['size'].isna() | (merged['size'] < min_obs)
    if thin.any():
        e = fit.groupby(entity_cols)[value_col].agg(['mean', 'std'])
        fb = df.merge(e, left_on=entity_cols, right_index=True, how='left')
        merged.loc[thin, 'mean'] = fb.loc[thin, 'mean']
        merged.loc[thin, 'std']  = fb.loc[thin, 'std']

    z = (merged[value_col] - merged['mean']) / merged['std'].replace(0, np.nan)
    df[f'{value_col}_z'] = z.fillna(0.0).astype(np.float32)
    return df
```

**Three fit modes (D-005):**

```python
# src/baselines/modes.py
def fit_mask_for(df, mode: str, test_ids=None):
    if mode == "main":      return ~df.case_id.isin(test_ids)
    if mode == "temporal":  return df.dt <= TRAIN_END          # day 60
    if mode == "spatial":   return pd.Series(True, index=df.index)  # own history
    raise ValueError(mode)
```

> Spatial uses each store's own history deliberately. A held-out store has no training history; in deployment a new store accumulates its own baseline while inheriting causal knowledge learned elsewhere. Only the **graph** is held out.

**Validation gate — run before M3:**
```python
for cls in ['REPLENISHMENT_FAILURE', 'DEMAND_SURGE_PROMO', 'CHRONIC_UNDERSTOCK']:
    print(cls, df[df.label == cls].pre_rate_z.mean().round(3))
# Means must separate clearly. Within ~0.2 of each other = grouping is wrong.
```

---

## 9. M3 — Symptom & Labelling

All thresholds from frozen config. **No literals.**

```python
# src/labeling/symptom.py
def flag_disruptions(df, th):
    """Disruption-grade = beyond THIS series' own p90, >= floor hours.
    Measured yield: 351,739 = 7.82% (vs 44.3% with any stockout)."""
    p = df.groupby(['store_id','product_id']).oos_hours.transform(
        lambda s: s.quantile(th['symptom']['disruption_percentile']))
    df['is_disruption'] = (df.oos_hours > p) & \
                          (df.oos_hours >= th['symptom']['disruption_floor_hours'])
    return df
```

```python
# src/labeling/rules.py
import numpy as np

def label_retail(d, th):
    """Seven classes. Measured distribution across 351,739 cases:
       REPLENISHMENT_FAILURE     82,683  23.51%   (opens empty, stays empty)
       CHRONIC_UNDERSTOCK        71,308  20.27%
       DEMAND_SURGE_PROMO        69,613  19.79%
       DEMAND_SURGE_UNEXPLAINED  46,324  13.17%
       AMBIGUOUS                 41,400  11.77%   -> abstention test set
       DEMAND_SURGE_WEATHER      23,183   6.59%
       LATE_REPLENISHMENT        17,228   4.90%   (opens empty, restocked)
    """
    a = th['attribution']
    surge   = d.pre_rate_z > a['surge_z']            # 1.0
    promo   = (d.discount < a['promo_discount_below']) | \
              (d.activity_flag == a['promo_activity_flag'])
    wet     = d.precpt_z > a['weather_z']            # 1.0
    chronic = d.oos_freq_7d > a['chronic_freq_7d']   # 0.3
    opens   = d.onset == th['window']['open_hour']

    return np.select(
        [opens & ~d.midday_restock,       # delivery never arrived
         opens &  d.midday_restock,       # delivery arrived late
         ~opens & surge & wet,
         ~opens & surge & promo,
         ~opens & surge,
         ~opens & ~surge & chronic],
        ['REPLENISHMENT_FAILURE', 'LATE_REPLENISHMENT',
         'DEMAND_SURGE_WEATHER',  'DEMAND_SURGE_PROMO',
         'DEMAND_SURGE_UNEXPLAINED', 'CHRONIC_UNDERSTOCK'],
        default='AMBIGUOUS')
```

**Chronic frequency — fitted, not leaked:**
```python
df['oos_freq_7d'] = (df[fit_mask].groupby(['store_id','product_id']).has_oos
                     .transform(lambda s: s.shift(1).rolling(7, min_periods=3).mean()))
# First 2 days of each series yield NaN -> fall to AMBIGUOUS. ~2% of rows.
```

---

## 10. M4 — Chain Builder

```python
# src/labeling/chains.py
BASE_HOPS = {                 # hops = EDGES, not nodes
    'CHRONIC_UNDERSTOCK':       1,
    'REPLENISHMENT_FAILURE':    2,
    'LATE_REPLENISHMENT':       2,
    'DEMAND_SURGE_UNEXPLAINED': 2,
    'DEMAND_SURGE_WEATHER':     3,
    'DEMAND_SURGE_PROMO':       3,
}

CHAIN_NODES = {
    'REPLENISHMENT_FAILURE':    ['ReplenishmentFailure','OpenStockout','ExtendedStockout'],
    'LATE_REPLENISHMENT':       ['LateReplenishment','OpenStockout','ExtendedStockout'],
    'DEMAND_SURGE_WEATHER':     ['PrecipitationAnomaly','DemandRateSurge',
                                 'EarlyDepletion','ExtendedStockout'],
    'DEMAND_SURGE_PROMO':       ['PromoEvent','DemandRateSurge',
                                 'EarlyDepletion','ExtendedStockout'],
    'DEMAND_SURGE_UNEXPLAINED': ['DemandRateSurge','EarlyDepletion','ExtendedStockout'],
    'CHRONIC_UNDERSTOCK':       ['ChronicUnderstock','ExtendedStockout'],
}

FEEDBACK_CHAIN = ['DemandRateSurge','EarlyDepletion','ExtendedStockout',
                  'CensoredDemand','UnderstatedForecast','ReplenishmentFailure',
                  'ExtendedStockout']          # 6 hops
```

**Feedback detection — on the FULL series, never the filtered subset:**

```python
def detect_feedback(df, th):
    """CRITICAL: compute shift(1) on the full daily series. Filtering to
    disruptions first makes 'previous row' mean 'previous disruption',
    which undercounts badly (3,898 vs the correct 11,303)."""
    f = th['feedback_loop']
    df = df.sort_values(['store_id','product_id','dt'])
    g  = df.groupby(['store_id','product_id'], sort=False)
    consecutive = (df.dt - g.dt.shift(1)).dt.days == 1

    df['is_feedback'] = (consecutive &
        (g.oos_hours.shift(1) >= f['prev_oos_hours_min']) &      # 4
        (g.pre_rate_z.shift(1) > f['prev_rate_z_min']) &         # 1.5
        (df.onset == 6) & df.is_disruption)
    return df
    # Measured: 11,303 cases | 9,176 series | 875 stores | all 18 cities
```

**Depth assignment:**
```python
d['hops'] = d.label.map(BASE_HOPS).astype(float)
d.loc[surge & (d.oos_hours >= 4) & (d.label != 'AMBIGUOUS'), 'hops'] += 1  # censored demand
d.loc[d.is_feedback, 'hops'] = 6
d['task'] = np.where(d.hops >= 3, 'AB', 'A')
```

**Measured distribution (310,339 attributable):** ≤2 hops 51.53% · 3 hops 14.93% · ≥4 hops 33.54% · mean 2.66 · max 6. Task B corpus = 150,423.

---

## 11. M5 — Gold Sampling

Stratified by class **and** depth, so Task B stays viable. Seeded and reproducible.

```python
# src/labeling/sample_gold.py
STRATA = {                        # D-007
    'CHRONIC_UNDERSTOCK':       25,
    'REPLENISHMENT_FAILURE':    25,   # non-feedback only
    'LATE_REPLENISHMENT':       25,   # non-feedback only
    'DEMAND_SURGE_UNEXPLAINED': 35,
    'DEMAND_SURGE_WEATHER':     35,
    'DEMAND_SURGE_PROMO':       35,
    'FEEDBACK_LOOP':            20,
}
MIN_FROM_HOLDOUT = 40             # D-010
HOLDOUT_START    = '2024-05-27'   # day 61

def sample_gold(df, seed=42):
    df = df.copy()
    df['stratum'] = np.where(df.is_feedback, 'FEEDBACK_LOOP', df.label)
    out, rng = [], np.random.default_rng(seed)

    for stratum, n in STRATA.items():
        pool = df[df.stratum == stratum]
        hold = pool[pool.dt >= HOLDOUT_START]
        main = pool[pool.dt <  HOLDOUT_START]
        n_hold = max(1, round(n * MIN_FROM_HOLDOUT / sum(STRATA.values())))
        out.append(hold.sample(n_hold, random_state=seed))
        out.append(main.sample(n - n_hold, random_state=seed))

    gold = pd.concat(out).sample(frac=1, random_state=seed)  # shuffle for annotation
    assert len(gold) == 200
    assert (gold.dt >= HOLDOUT_START).sum() >= MIN_FROM_HOLDOUT
    assert gold.case_id.is_unique
    return gold
```

**Resulting corpora:** Task A = 200 (floor 21.50%) · Task B = 125 (floor 28.00%).

---

## 12. M6 — Annotation Tooling

**The dossier must provably exclude labels and model output, or the blind annotation is not blind.**

```python
# src/annotation/dossier.py
FORBIDDEN = {'label','stratum','root_cause','hops','task','is_feedback',
             'is_disruption','pre_rate_z','oos_freq_7d','precpt_z'}

def build_dossier(case, history, peers) -> dict:
    d = {
        'case_id': case.case_id,
        'store': int(case.store_id), 'product': int(case.product_id),
        'date': str(case.dt.date()),
        'hourly_sales':  [round(float(x),2) for x in case.hours_sale],
        'hourly_stock':  [int(x) for x in case.hours_stock_status],
        'own_normal_week': history.profile,      # raw, not z-scored
        'peers_same_day':  peers.profile,
        'weather': {'rain': float(case.precpt), 'temp': float(case.avg_temperature)},
        'promotion': {'discount': float(case.discount),
                      'activity': int(case.activity_flag)},
        'prior_7_days': history.last7,
    }
    leaked = FORBIDDEN & set(d)
    if leaked:
        raise AssertionError(f"Dossier leaks derived fields: {leaked}")
    return d
```

```python
# src/annotation/agreement.py
from sklearn.metrics import cohen_kappa_score

def report_agreement(a1: pd.Series, a2: pd.Series):
    k = cohen_kappa_score(a1, a2)
    agree = (a1 == a2).mean()
    disputed = a1.index[a1 != a2].tolist()
    return {'kappa': k, 'raw_agreement': agree,
            'n_disputed': len(disputed), 'disputed_ids': disputed}
```

**Protocol.** 10-case pilot in W3 → revise instrument if κ is poor → full 200 → adjudicate → freeze. Annotator 2 is the supervisor (D-009). Silver-label accuracy = agreement between derived labels and adjudicated gold, reported **per class** and **per period** (D-010).

---

## 13. M7 — Graph Builder

```python
# src/graph/build.py
from statsmodels.stats.multitest import multipletests

def build(events, ontology, th):
    # Filter 1 -- temporal precedence. Free; removes most spurious pairs.
    cands = [(a,b) for a,b in candidate_pairs(events)
             if a.timestamp is None or a.timestamp < b.timestamp]

    # Filter 2 -- ontological admissibility (declared, auditable prior)
    cands = [(a,b) for a,b in cands if ontology.allows(a.event_type, b.event_type)]

    # Filter 3 -- statistical weighting, stratified on confounders
    edges, pvals = [], []
    for a,b in cands:
        lift, ci, p, n = conditional_lift(a, b, events,
                                          strata=th['statistics']['strata'])
        edges.append(CausalEdge(f"e_{len(edges)}", a.event_id, b.event_id,
                                ontology.edge_type(a,b), lift, ci[0], ci[1],
                                1.0, n, "observed"))
        pvals.append(p)

    keep, p_adj, _, _ = multipletests(pvals, alpha=th['statistics']['alpha'],
                                      method=th['statistics']['correction'])
    return [replace(e, p_adj=p) for e,p,k in zip(edges,p_adj,keep) if k]
```

**Granger:** L3 `max_lag=7` (90 days). L2 `max_lag=3` (15 days) — if unstable, drop Granger for L2 and use lift only, and **say so**.

**Neo4j indexes:**
```cypher
CREATE INDEX event_lookup FOR (e:Event) ON (e.store_id, e.product_id, e.dt);
CREATE INDEX event_type   FOR (e:Event) ON (e.event_type);
CREATE INDEX firm_name    FOR (f:Firm)  ON (f.name);
```

---

## 14. M8 — Retrieval

**No LLM in this module.**

```python
# src/retrieval/traverse.py
def retrieve_paths(graph, symptom, *, max_hops=5, beam=20,
                   min_weight=0.1, fanout_cap=50):
    """Backward enumeration from an observed symptom.

    fanout_cap [D-011]: city-level context nodes (e.g. precipitation)
    connect to thousands of store-level nodes. Without a cap they dominate
    the candidate set. recall@k is reported with AND without it.
    """
    frontier, complete = [(symptom, [], 1.0)], []

    for _ in range(max_hops):
        scored = []
        for node, path, score in frontier:
            incoming = graph.incoming(node, min_weight=min_weight)
            incoming = sorted(incoming, key=lambda e: -e.weight)[:fanout_cap]
            seen = {s.event_id for s, _ in path}
            for e in incoming:
                src = graph.node(e.source_id)
                if src.timestamp and node.timestamp and src.timestamp >= node.timestamp:
                    continue                     # temporal precedence
                if src.event_id in seen:
                    continue                     # cycle guard -- L1 needs this
                cand = (src, path + [e], score * e.weight)
                scored.append(cand)
                if graph.is_root_candidate(src):
                    complete.append(cand)
        frontier = sorted(scored, key=lambda x: -x[2])[:beam]

    return sorted(complete, key=lambda x: -x[2])
```

**Near-tie flag (D-006):**
```python
def is_near_tie(paths, gap=0.10):
    return len(paths) >= 2 and abs(paths[0][2] - paths[1][2]) < gap
```

### 🚦 Gate 2 — measure before writing any prompt

| `recall@10` | Action |
|---|---|
| > 0.80 | Proceed to M9 |
| 0.50–0.80 | Widen beam, raise hops, lower `min_weight`, retry |
| < 0.50 | **Stop.** The graph is wrong — return to M7 |

---

## 15. M9 — LLM Layer

Three jobs only: **rank · explain · abstain.**

```python
# src/reasoning/prompt.py
SYSTEM = """You are a supply chain root cause analyst.

You receive an observed symptom and candidate causal paths retrieved from a
validated causal graph. Each step carries an edge_id, a statistical weight and
a confidence interval.

Your tasks:
1. Select the single most plausible path, or abstain.
2. Explain it in plain business language.
3. Cite the edge_id supporting every claim you make.

Hard rules:
- Use ONLY the supplied edges. Never invent a relationship.
- If no path is adequately supported, return verdict="insufficient_evidence".
- Prefer stronger statistical support over the more narratively satisfying path.
- A larger absolute magnitude is not evidence; deviation from the entity's own
  baseline is.

Return JSON matching the schema exactly."""
```

```python
# src/reasoning/schema.py
OUTPUT_SCHEMA = {
  "verdict": "diagnosis | insufficient_evidence",
  "root_cause": {"node_id": "str", "label": "str"},
  "path": [{"edge_id": "str", "from": "str", "to": "str", "claim": "str"}],
  "narrative": "str",
  "confidence": "float 0-1",
  "evidence_refs": ["edge_id"],
}
```

```python
# src/reasoning/grounding.py
def grounding_rate(output: dict, graph) -> float:
    """Headline safety metric. Fabrication is mechanically detectable
    because every claim must carry an edge_id."""
    refs = output.get('evidence_refs', [])
    if not refs:
        return 1.0 if output['verdict'] == 'insufficient_evidence' else 0.0
    return sum(r in graph.edge_ids for r in refs) / len(refs)
```

**Retry with exponential backoff** per `model.yaml`; log every attempt; never swallow a failure.

---

## 16. M10 — Evaluation Harness

**Two tasks, evaluated separately (D-003).**

```python
# src/evaluation/metrics.py
TASK_A = ['acc@1', 'acc@3', 'macro_f1', 'per_class_f1']
TASK_B = ['path_precision','path_recall','path_f1','path_f2',
          'exact_match','directional_accuracy','hop_completeness']
ALWAYS = ['grounding_rate','abstention_p','abstention_r','ece',
          'retrieval_recall','latency_s','tokens','cost_usd']

FLOORS = {'A': {'gold': 21.50, 'natural': 26.64},
          'B': {'gold': 28.00, 'natural': 46.28}}

def evaluate(results, gold, task: str):
    subset = gold if task == 'A' else gold[gold.task == 'AB']
    out = {'task': task, 'n': len(subset), 'floor': FLOORS[task]['gold']}
    out.update(compute(results, subset, TASK_A if task=='A' else TASK_B))
    out.update(compute(results, subset, ALWAYS))

    # Depth-banded -- required, never aggregate-only
    for lo, hi in [(1,2),(3,3),(4,6)]:
        band = subset[subset.hops.between(lo,hi)]
        if len(band):
            out[f'band_{lo}_{hi}'] = compute(results, band, ['acc@1'])

    # Near-tie subset [D-006]
    nt = subset[subset.near_tie]
    out['near_tie_n'] = len(nt)
    out['near_tie_acc'] = compute(results, nt, ['acc@1'])['acc@1'] if len(nt) else None
    return out
```

> **Macro-F1 is mandatory alongside accuracy.** `LATE_REPLENISHMENT` is 4.90% of the corpus; a system failing it entirely still scores well on plain accuracy.

---

## 17. M11 — Experiment Runner

```python
# src/runner/run.py
def run_experiment(exp_id: str, seed: int):
    cfg   = load_config(f"experiments/{exp_id}")
    gold  = pd.read_parquet("data/processed/gold_200.parquet")
    out   = Path(f"results/raw/{exp_id}_seed{seed}.parquet")
    done  = read_done(out)                       # resume support

    meta = {'exp_id': exp_id, 'seed': seed,
            'git_commit': git_sha(), 'config_hash': config_hash('thresholds','model'),
            'model_version': cfg.get('model'), 'started': utcnow()}

    for case in tqdm(gold.itertuples(), total=len(gold)):
        if case.case_id in done:
            continue
        try:
            r = PIPELINES[cfg['method']](case, cfg, seed)
        except Exception as exc:
            log.exception("case %s failed", case.case_id)
            r = {'error': str(exc)}
        append_row(out, {**meta, **asdict_case(case), **r})   # per-case write
```

---

## 18. M12 — Statistics & Reporting

```python
# src/reporting/stats.py
from statsmodels.stats.contingency_tables import mcnemar
from scipy.stats import wilcoxon, friedmanchisquare
from statsmodels.stats.multitest import multipletests

def compare_pair(a_correct, b_correct, a_score, b_score):
    tbl = [[((a_correct)&(b_correct)).sum(), ((a_correct)&(~b_correct)).sum()],
           [((~a_correct)&(b_correct)).sum(), ((~a_correct)&(~b_correct)).sum()]]
    return {'mcnemar_p': mcnemar(tbl, exact=True).pvalue,
            'wilcoxon_p': wilcoxon(a_score, b_score).pvalue}

def bootstrap_ci(values, n=10_000, seed=42):
    rng = np.random.default_rng(seed)
    means = [rng.choice(values, len(values), replace=True).mean() for _ in range(n)]
    return np.percentile(means, [2.5, 97.5])
```

**Every headline number is reported as `mean [95% CI]`.** Holm–Bonferroni across the baseline-vs-proposed comparisons; both raw and adjusted p-values shown.

---

# Part 3 — Experiments

## 19. Experiment Registry

**18 runs.** Generative runs execute at 3 seeds; deterministic runs once.

### Comparison conditions

| ID | Method | Graph | LLM | Seeds | Isolates |
|---|---|:-:|:-:|:-:|---|
| **EXP-00** | Majority class | ✗ | ✗ | 1 | **The floor: 21.50% (A) / 28.00% (B)** |
| EXP-01 | Unstructured LLM | ✗ | ✓ | 3 | Value of structure |
| EXP-02 | Vector RAG | ✗ | ✓ | 3 | Structure vs similarity |
| EXP-03 | Statistical only | ✓ | ✗ | 1 | Value of generative reasoning |
| EXP-04 | Traversal only | ✓ | ✗ | 1 | Reasoning vs mechanical selection |
| **EXP-05** | **Proposed** | ✓ | ✓ | 3 | **Complete system** |

> **EXP-03 defined precisely:** return the single highest-lift incoming edge of the symptom node; report its source as the root cause. One hop, no LLM, no path.

### Transfer conditions

| ID | Condition | Baselines from | Graph from | Seeds |
|---|---|---|---|:-:|
| EXP-06 | Six unseen cities | Each store's own history | Cities 1–12 | 3 |
| EXP-07 | Unseen final month | **Days 1–60 only** | Days 1–60 | 3 |
| EXP-08 | Supplier propagation | — | L1 topology, injected shock | 3 |

### Ablations (on EXP-05)

| ID | Change | Seeds | Tests |
|---|---|:-:|---|
| **ABL-01** | `max_hops = 1` | 3 | **Decisive** — is multi-hop needed at all? |
| ABL-02 | `max_hops = 2` | 3 | How much depth? |
| ABL-03 | `max_hops = 3` | 3 | " |
| ABL-04 | Temporal filter off | 3 | Value of precedence |
| ABL-05 | Ontology off | 3 | Value of the domain prior |
| ABL-06 | Weights uniform | 3 | Value of significance testing |
| ABL-07 | Abstention off | 3 | Cost of forcing an answer |
| ABL-08 | Larger model (120B) | 3 | Does a larger model improve on the primary? |
| ABL-09 | Beam 5 / 50 | 2 | Search breadth trade-off |

**ABL-01 expectation:** comparable on Task A, poor on Task B. If it does well on Task B, the central premise requires revision — report it.

---

## 20. Run Order & Dependencies

```
M1 → M2 → M3 → M4 → M5 ──┬──────────────► M6 annotation (W3–W6, background)
                         │
                         └──► M7 graph ──► M8 retrieval ──► 🚦 GATE 2
                                                              │
                                                              ▼
                                                        M9 LLM layer
                                                              │
   ┌──────────────────────────────────────────────────────────┘
   ▼
EXP-00, 03, 04, ABL-10   (deterministic — run first, cheap, no API)
   ▼
EXP-01, 02, 05   (main comparison — needs gold frozen)
   ▼
ABL-01 … 09      (needs EXP-05 working)
   ▼
EXP-06, 07, 08   (needs separate graph builds per D-005)
```

**Parallelisable:** EXP-01/02/05 across seeds · all ABL runs · EXP-06/07 once their graphs exist.
**Blocking:** nothing runs before Gate 2 passes. EXP-06/07 require **separate graph builds** — do not reuse the main graph.

---

## 21. Cost & Time Budget

| Group | Runs | Cases | Seeds | Calls |
|---|:-:|:-:|:-:|---:|
| EXP-01, 02, 05 | 3 | 200 | 3 | 1,800 |
| EXP-06, 07, 08 | 3 | 200 | 3 | 1,800 |
| ABL-01 … 08 | 8 | 200 | 3 | 4,800 |
| ABL-09 | 1 | 200 | 2 | 400 |
| EXP-00, 03, 04, ABL-10 | 3 | 200 | 1 | 0 |
| **Total** | **18** | | | **≈8,800** |

At ~3,000 tokens/call ≈ **26M tokens**. Add ~25% for development iteration.

**Reduction levers if over budget, in order:**
1. ABL-02/03 to 1 seed (−1,600 calls)
2. Drop ABL-09 (−400)
3. Drop EXP-08 (−600)
4. Ablations to 1 seed (−3,200)

The minimum defensible set — EXP-00…05 plus ABL-01 — is **2,400 calls ≈ 7.2M tokens**.

---

## 22. Checkpoint & Resume

Results are written **per case**, never per run.

```python
def append_row(path, row):
    pd.DataFrame([row]).to_parquet(path, engine='fastparquet',
                                   append=path.exists(), index=False)

def read_done(path):
    return set(pd.read_parquet(path).case_id) if path.exists() else set()
```

A run dying at case 87 resumes at 88. Never restart a completed run — it costs money and changes nothing.

---

# Part 4 — Quality Gates

## 23. Automated Leakage Assertions

**D-005 is currently a written rule. Written rules get broken at 11pm in week 7. Make it a runtime assertion.**

```python
# src/core/assertions.py
class LeakageError(AssertionError):
    pass

def assert_fit_mask_valid(df, fit_mask):
    if fit_mask is None:
        raise LeakageError("fit_mask is required -- no full-input default [D-005]")
    if len(fit_mask) != len(df):
        raise LeakageError(f"fit_mask length {len(fit_mask)} != df {len(df)}")
    if fit_mask.all() and _mode() != "spatial":
        raise LeakageError("fit_mask covers ALL rows outside spatial mode [D-005]")

def assert_no_test_in_fit(fit_mask, df, test_ids):
    leaked = set(df.loc[fit_mask, 'case_id']) & set(test_ids)
    if leaked:
        raise LeakageError(f"{len(leaked)} test cases inside fit set: "
                           f"{list(leaked)[:5]}")

def assert_graph_excludes(graph, test_ids):
    used = {c for e in graph.edges for c in e.attributes.get('case_ids', [])}
    leaked = used & set(test_ids)
    if leaked:
        raise LeakageError(f"Graph built using {len(leaked)} test cases")

def assert_temporal_split(df, fit_mask, train_end):
    if (df.loc[fit_mask, 'dt'] > train_end).any():
        raise LeakageError(f"fit set contains dates after {train_end}")
```

**Called at:** M2 entry (every call) · M7 exit · every EXP-06/07 run start.

---

## 24. Unit Test Inventory

| Module | Test | Edge cases |
|---|---|---|
| M1 | Array explosion | All-zero stock · all-one stock · single sale hour |
| M1 | Onset detection | Stockout at hour 6 · at hour 22 · none |
| M1 | Mid-day restock | 1→0 at boundary · multiple transitions |
| M1 | LaDe parsing | Cross-midnight negatives · null typecode |
| M2 | Z-score | Zero variance series · single observation · NaN handling |
| M2 | **fit_mask** | **Missing mask raises · all-True raises · length mismatch raises** |
| M3 | Labelling | Each of 7 classes hit · threshold boundary values |
| M3 | Chronic rolling | First 2 days yield NaN |
| M4 | **Feedback** | **Non-consecutive days excluded · full-series shift not subset** |
| M4 | Hop assignment | Feedback overrides base · censored-demand increment |
| M5 | Sampling | Exactly 200 · ≥40 holdout · unique ids · seed reproducible |
| M6 | **Dossier** | **Forbidden field raises** |
| M7 | Filters | Precedence rejects same-timestamp · ontology rejects reverse |
| M7 | BH correction | Known p-vector gives expected rejections |
| M8 | Traversal | Cycle terminates · fan-out cap applied · beam respected |
| M8 | Near-tie | Gap exactly 0.10 = not a tie |
| M9 | Grounding | Fake edge_id detected · empty refs + abstain = 1.0 |
| M10 | Metrics | Perfect prediction = 1.0 · all-wrong = 0.0 · macro vs micro differ |

Bold entries are the ones that protect a frozen decision. Write those first.

---

## 25. Validation Gates

### 🚦 Gate 1 — W2 — Does ground truth exist?

| Check | Pass criterion | Measured |
|---|---|---|
| Disruption rate | 5–10% of rows | ✅ 7.82% |
| AMBIGUOUS share | 10–25% | ✅ 11.77% |
| Min class share | ≥5% | ✅ 4.90% |
| Feedback cases | ≥2,000 | ✅ 11,303 |
| Hand-check 50 | Agree with ≥40 | ⬜ pending |

**Fallback:** stop and fix. Nothing downstream is worth doing.

### 🚦 Gate 2 — W4 — Is the true path retrievable?

| `recall@10` | Action |
|---|---|
| > 0.80 | Proceed |
| 0.50–0.80 | Widen beam/hops, lower `min_weight` |
| < 0.50 | Return to M7 |

**Fallback:** reduce to 3-hop chains and state the restriction.

### 🚦 Gate 3 — W7 — Do results exist?

All of EXP-00…05 complete at 3 seeds with CIs.

**Fallback order:** drop ablations → drop EXP-08 → drop EXP-06. **Never drop EXP-00…05.**

---

## 26. Reproducibility Checklist

- [ ] `requirements.txt` fully pinned
- [ ] Every result row carries `git_commit`, `config_hash`, `model_version`, `seed`
- [ ] Model version pinned in `model.yaml`; temperature 0.0
- [ ] Seeds `[42, 43, 44]` fixed; sampler seeded
- [ ] `config/thresholds.yaml` unchanged since 25 Sep 2026 — verify by hash
- [ ] Gold set frozen and hashed after adjudication
- [ ] Every figure generated by a script from a named result file
- [ ] No manual numbers anywhere in tables
- [ ] `README.md` states the exact command sequence to reproduce

---

# Part 5 — Outputs

## 27. Result Schema

One row per case per run per seed. **Tables and figures generate from this file; nothing is typed by hand.**

```python
RESULT_COLUMNS = [
    # provenance
    'exp_id','seed','git_commit','config_hash','model_version','timestamp',
    # case
    'case_id','store_id','product_id','dt','city_id',
    'true_label','true_hops','task','near_tie','in_holdout_month',
    # prediction
    'pred_label','pred_verdict','pred_confidence',
    'pred_path','pred_edge_ids','narrative',
    # correctness
    'correct_at1','correct_at3',
    'path_precision','path_recall','path_f1','exact_match',
    'directional_accuracy','hop_completeness',
    # faithfulness
    'grounding_rate','n_hallucinated_edges',
    # retrieval
    'retrieval_hit_at10','n_candidate_paths','top1_weight','top2_weight',
    # efficiency
    'latency_s','prompt_tokens','completion_tokens','cost_usd',
    # failure
    'error',
]
```

---

## 28. Figure Generation

| # | Figure | Source | Script |
|---|---|---|---|
| 1 | System architecture | — | hand-drawn, §6 |
| 2 | Stockout onset histogram, bimodality annotated | `labelled.parquet` | `fig_onset.py` |
| 3 | Chain depth distribution | `chains.parquet` | `fig_depth.py` |
| 4 | Worked 6-hop feedback example | one case | `fig_feedback.py` |
| 5 | Method comparison, Task A and B | `results/metrics/` | `fig_comparison.py` |
| 6 | Depth-banded accuracy | `results/metrics/` | `fig_bands.py` |
| 7 | Calibration plot | `results/raw/` | `fig_calibration.py` |
| 8 | Grounding rate by method | `results/raw/` | `fig_grounding.py` |
| 9 | Transfer: baseline vs spatial vs temporal | `results/metrics/` | `fig_transfer.py` |

---

## 29. Thesis Chapter Mapping

| Chapter | Source |
|---|---|
| Methodology | `THESIS_FRAMEWORK.md` §8 + this doc §6–18 |
| Dataset audit | `METHODOLOGY.md` §2 — measured figures |
| Benchmark construction | M3–M6 · **the principal contribution** |
| Implementation | §6–18 architecture and modules |
| Experimental design | `EXPERIMENTAL_DESIGN.md` + §19–21 |
| Results | `results/tables/` + figures 5–9 |
| Error analysis | Failure taxonomy from `results/raw/` |
| Limitations | `THESIS_FRAMEWORK.md` §7.2 boundaries |
| Pre-registration appendix | `DECISION_LOG.md` D-001 … D-011 |

---

## Build Order — The Only Sequence That Works

```
W0  env · repo · configs · schema · leakage assertions (§23)
W1  M1 ingest · M2 baselines  →  verify z-scores separate classes
W2  M3 labelling · M4 chains  →  🚦 GATE 1
W3  M5 sampling · M6 dossiers · 10-case pilot · M7 graph
    → LAUNCH ANNOTATION (runs W3–W6)
W4  M8 retrieval  →  🚦 GATE 2  (no prompts before this passes)
W5  M9 LLM layer  →  one case end-to-end
W6  M10 harness · EXP-00, 03, 04, ABL-10 · freeze gold · compute κ
W7  EXP-01, 02, 05 · ablations · transfers  →  🚦 GATE 3
W8  Error analysis · figures · results chapter
W9  Write · revise · submit
```

**Do not start M9 before M3 is frozen.** The most common failure in projects of this shape is building the interesting part first and discovering in week 9 that there is nothing to evaluate it against.
