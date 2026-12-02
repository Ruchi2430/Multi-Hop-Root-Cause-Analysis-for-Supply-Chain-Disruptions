"""Causal graph construction: three filters applied in order.

    1. Temporal precedence   - a cause must be able to precede its effect
    2. Ontological whitelist - only declared edge types may exist
    3. Statistical weighting - conditional lift, significance tested,
                               corrected for multiple comparisons

Filters 1 and 2 are free and remove most spurious candidates before any test
is run. Filter 3 decides which survivors are supported by the data.

The graph is TYPE-LEVEL. Edge weights are estimated once from the training
pool; a case is diagnosed by activating the node types its evidence supports
(see `nodes.py`) and traversing the weighted type graph restricted to those.
This keeps the graph small enough to reason over exhaustively while leaving
per-case behaviour driven entirely by that case's own evidence.

Run:  python -m src.graph.build
Out:  data/processed/causal_graph.json
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import fisher_exact
from statsmodels.stats.multitest import multipletests

from src.graph.nodes import NodeActivator

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data" / "processed" / "graph_corpus.parquet"
ONTOLOGY = ROOT / "config" / "ontology.yaml"
OUT = ROOT / "data" / "processed" / "causal_graph.json"


@dataclass
class Edge:
    edge_id: str
    source: str
    target: str
    weight: float           # conditional lift
    ci_low: float
    ci_high: float
    p_raw: float
    p_adj: float
    n_support: int          # cases where source and target both active
    n_source: int
    lag: int = 0
    provenance: str = "observed"


def _lift_with_ci(a: np.ndarray, b: np.ndarray) -> tuple:
    """P(b | a) / P(b), with a bootstrap-free log-ratio interval.

    `a` and `b` are boolean activation vectors over the training pool.
    """
    n = len(a)
    n_a = int(a.sum())
    n_b = int(b.sum())
    n_ab = int((a & b).sum())
    if n_a == 0 or n_b == 0:
        return 0.0, 0.0, 0.0, 1.0, 0, n_a

    p_b_given_a = n_ab / n_a
    p_b = n_b / n
    lift = p_b_given_a / p_b if p_b > 0 else 0.0

    # Fisher exact on the 2x2 table -- appropriate for sparse activations.
    table = [[n_ab, n_a - n_ab],
             [n_b - n_ab, n - n_a - n_b + n_ab]]
    try:
        _, p = fisher_exact(table, alternative="greater")
    except ValueError:
        p = 1.0

    # Log-ratio standard error, Katz method.
    if n_ab and n_b:
        se = np.sqrt(max(1/n_ab - 1/n_a + 1/n_b - 1/n, 0))
        lo = float(lift * np.exp(-1.96 * se))
        hi = float(lift * np.exp(1.96 * se))
    else:
        lo = hi = lift
    return float(lift), lo, hi, float(p), n_ab, n_a


# Hold-out splits for the transfer conditions (EXP-07, EXP-08). The graph must
# be estimated WITHOUT seeing the held-out cities or period, or the transfer
# result is contaminated: a graph fitted on the test region has already learned
# the structure the experiment claims to be transferring.
# Defaults only. The split is DECLARED in the experiment config -- exp_07 lists
# holdout_cities, exp_08 gives train_end -- and those values win, so the split a
# reader sees in the config is the split that ran. Duplicating them here would
# let the two drift apart silently.
HOLDOUT_CITIES = [12, 13, 14, 15, 16, 17]      # 6 of 18, the last by id
TRAIN_END = "2024-05-26"                       # day 60; D-010 holds out day 61+


def fit_mask(pool, mode: str | None, cfg: dict | None = None):
    """Rows of the corpus the graph may be estimated from."""
    cfg = cfg or {}
    if mode in (None, "main"):
        return pool.index == pool.index          # everything
    if mode == "spatial":
        cities = cfg.get("holdout_cities", HOLDOUT_CITIES)
        return ~pool.city_id.isin(cities)
    if mode == "temporal":
        end = str(cfg.get("train_end", TRAIN_END))
        return pool.dt <= end
    raise ValueError(f"unknown fit_mode '{mode}'")


def build(alpha: float = 0.05, min_support: int = 30,
          temporal_filter: bool = True, ontology_filter: bool = True,
          fit_mode: str | None = None, exp_cfg: dict | None = None,
          out: Path | None = None) -> dict:
    if not CORPUS.exists():
        raise RuntimeError("graph corpus missing. Run: python -m src.graph.corpus")
    pool = pd.read_parquet(CORPUS)
    onto = yaml.safe_load(ONTOLOGY.read_text(encoding="utf-8"))

    # The hold-out is applied BEFORE anything is fitted. NodeActivator learns
    # activation quantiles from the pool it is given, so fitting it first and
    # masking afterwards would let the held-out cities or period set the
    # thresholds -- a leak that would flatter the transfer result while looking
    # like a correct split.
    if fit_mode not in (None, "main"):
        m = fit_mask(pool, fit_mode, exp_cfg)
        n_before = len(pool)
        pool = pool[m].reset_index(drop=True)
        print(f"FIT MODE {fit_mode.upper()}: estimating on {len(pool):,} of "
              f"{n_before:,} cases; the rest are held out and unseen")

    activator = NodeActivator().fit(pool)
    acts = activator.activate_frame(pool)
    present = [c for c in acts.columns]
    n_dis = int(pool.is_disruption.sum())

    print(f"corpus {len(pool):,} cases  ({n_dis:,} disruption / "
          f"{len(pool)-n_dis:,} control)  |  {len(present)} node types")
    for c in sorted(present, key=lambda x: -acts[x].sum()):
        print(f"    {c:<24}{int(acts[c].sum()):>8,}  ({100*acts[c].mean():5.2f}%)")

    # ---- filter 1 + 2: candidates from the declared ontology only --------
    allowed = [(e["from"], e["to"], e.get("lag", 0)) for e in onto["allowed_edges"]]
    forbidden = {(e["from"], e["to"]) for e in onto["forbidden_edges"]}
    if not ontology_filter:
        # ABL-05. Every ordered pair of observed node types becomes a
        # candidate, so the declared domain prior contributes nothing and only
        # the statistical filter remains. Self-loops stay excluded: a node
        # cannot cause itself, which is arithmetic, not domain knowledge.
        obs = sorted(acts)
        cands = [(x, y, 0) for x in obs for y in obs if x != y]
        print(f"ONTOLOGY FILTER OFF: {len(cands)} candidates from "
              f"{len(obs)} observed node types")
    else:
        cands = [(s, t, lag) for s, t, lag in allowed
                 if (s, t) not in forbidden and s in acts and t in acts]

    if not temporal_filter:
        # ABL-04. Temporal precedence is carried by edge DIRECTION -- the
        # ontology declares cause -> effect. Disabling the filter admits the
        # reverse of every candidate, so the graph may propose effect -> cause.
        rev = [(t, s, lag) for s, t, lag in cands]
        cands = list(dict.fromkeys(cands + rev))
        print(f"TEMPORAL FILTER OFF: reversed edges admitted, "
              f"{len(cands)} candidates")
    print(f"\ncandidate edges: {len(allowed)} declared "
          f"-> {len(cands)} with both endpoints observed")

    # ---- filter 3: statistical weighting ---------------------------------
    rows, pvals = [], []
    for i, (s, t, lag) in enumerate(cands):
        lift, lo, hi, p, n_ab, n_s = _lift_with_ci(
            acts[s].to_numpy(), acts[t].to_numpy())
        rows.append(Edge(f"e_{i:03d}", s, t, round(lift, 4), round(lo, 4),
                         round(hi, 4), p, 1.0, n_ab, n_s, lag))
        pvals.append(p)

    keep, p_adj, _, _ = multipletests(pvals, alpha=alpha, method="fdr_bh")
    edges, structural = [], []
    for e, p, k in zip(rows, p_adj, keep):
        e.p_adj = float(p)
        if k and e.n_support >= min_support and e.weight > 1.0:
            edges.append(e)
        elif e.lag > 0:
            # A lagged edge links two consecutive days. It cannot be estimated
            # from within-case activations, which describe a single day. The
            # edge is declared in the ontology, so it is retained at neutral
            # weight and marked structural rather than silently dropped.
            e.weight, e.ci_low, e.ci_high = 1.0, 1.0, 1.0
            e.provenance = "structural: lagged, not estimable within-case"
            structural.append(e)
            edges.append(e)

    print(f"\nafter Benjamini-Hochberg (alpha={alpha}) and support >= {min_support}:")
    print(f"  {len(edges)} of {len(rows)} candidate edges retained\n")
    print(f"  {'edge':<46}{'lift':>7}{'95% CI':>16}{'p_adj':>10}{'n':>8}")
    print("  " + "-"*88)
    for e in sorted(edges, key=lambda x: -x.weight):
        print(f"  {e.source+' -> '+e.target:<46}{e.weight:>7.2f}"
              f"{f'[{e.ci_low:.2f}, {e.ci_high:.2f}]':>16}"
              f"{e.p_adj:>10.2e}{e.n_support:>8,}")

    if structural:
        print(f"\n  retained as structural ({len(structural)}):")
        for e in structural:
            print(f"    {e.source} -> {e.target:<26} lag={e.lag}, weight set to 1.0")

    kept_ids = {e.edge_id for e in edges}
    dropped = [e for e in rows if e.edge_id not in kept_ids]
    if dropped:
        print(f"\n  dropped ({len(dropped)}):")
        for e in dropped:
            why = ("lift <= 1" if e.weight <= 1.0
                   else f"support {e.n_support} < {min_support}" if e.n_support < min_support
                   else f"p_adj {e.p_adj:.3f}")
            print(f"    {e.source} -> {e.target:<26} {why}")

    graph = {
        "n_corpus": int(len(pool)),
        "n_disruption": int(pool.is_disruption.sum()),
        "alpha": alpha,
        "min_support": min_support,
        "correction": "fdr_bh",
        "activation_cuts": {k: round(v, 4) for k, v in activator.cut.items()},
        "node_types": sorted(present),
        "root_candidates": onto["root_candidates"],
        "temporal_filter": temporal_filter,
        "ontology_filter": ontology_filter,
        "fit_mode": fit_mode or "main",
        "edges": [asdict(e) for e in edges],
    }
    target = out or OUT
    target.write_text(json.dumps(graph, indent=2))
    print(f"\nwritten {target}  ({len(edges)} edges)")
    return graph


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-temporal-filter", action="store_true",
                    help="ABL-04: admit reversed edges as candidates too")
    ap.add_argument("--no-ontology-filter", action="store_true",
                    help="ABL-05: every ordered pair becomes a candidate")
    ap.add_argument("--fit-mode", choices=["main", "spatial", "temporal"],
                    help="EXP-07/08: estimate on held-in data only")
    ap.add_argument("--exp", help="read the split from this experiment config")
    ap.add_argument("--out", help="write here instead of the default graph")
    a = ap.parse_args()
    exp_cfg = None
    if a.exp:
        from src.core.config import load as _load
        exp_cfg = _load(f"experiments/{a.exp}")
    build(temporal_filter=not a.no_temporal_filter,
          ontology_filter=not a.no_ontology_filter,
          fit_mode=a.fit_mode, exp_cfg=exp_cfg,
          out=Path(a.out) if a.out else None)
