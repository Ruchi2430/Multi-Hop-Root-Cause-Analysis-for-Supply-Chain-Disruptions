"""Task A and Task B metrics, reported separately [D-003].

Task A  root cause localisation   - all 200 gold cases, floor 17.50%
Task B  chain reconstruction      - the 125 cases with >= 3 hops, floor 28.00%

Every metric is additionally reported stratified by depth band, and on the
near-tie subset [D-006].
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CLASSES = [
    "REPLENISHMENT_FAILURE", "LATE_REPLENISHMENT",
    "DEMAND_SURGE_WEATHER", "DEMAND_SURGE_PROMO",
    "DEMAND_SURGE_UNEXPLAINED", "CHRONIC_UNDERSTOCK",
]

# Reference chains per class. Hops = edges = len(nodes) - 1.
CHAIN_NODES = {
    "REPLENISHMENT_FAILURE":    ["ReplenishmentFailure", "OpenStockout", "ExtendedStockout"],
    "LATE_REPLENISHMENT":       ["LateReplenishment", "OpenStockout", "ExtendedStockout"],
    "DEMAND_SURGE_WEATHER":     ["PrecipitationAnomaly", "DemandRateSurge",
                                 "EarlyDepletion", "ExtendedStockout"],
    "DEMAND_SURGE_PROMO":       ["PromoEvent", "DemandRateSurge",
                                 "EarlyDepletion", "ExtendedStockout"],
    "DEMAND_SURGE_UNEXPLAINED": ["DemandRateSurge", "EarlyDepletion", "ExtendedStockout"],
    "CHRONIC_UNDERSTOCK":       ["ChronicUnderstock", "ExtendedStockout"],
}
FEEDBACK_CHAIN = ["DemandRateSurge", "EarlyDepletion", "ExtendedStockout",
                  "CensoredDemand", "UnderstatedForecast",
                  "ReplenishmentFailure", "ExtendedStockout"]

# Declared node vocabulary. Anything outside it counts as fabrication.
#
# This is read from the ontology, NOT derived from the reference chains.
# Deriving it from CHAIN_NODES omitted HolidayEvent -- a declared node type
# that appears in the prompt's own permitted list -- and every legitimate use
# of it was being counted as an invented node. That inflated the measured
# fabrication rate of three conditions.
#
# Entity types (Store, Product, City, Category*) are excluded: they identify
# what a case is about, and never appear as steps in a causal chain.
def _load_vocab() -> list[str]:
    import yaml
    from pathlib import Path as _P
    spec = yaml.safe_load(
        (_P(__file__).resolve().parents[2] / "config" / "ontology.yaml")
        .read_text(encoding="utf-8"))
    kinds = ("context", "state", "event")
    return sorted({n for k in kinds for n in spec["node_types"].get(k, [])})


VOCAB = _load_vocab()

FLOORS = {"A": {"gold": 21.50, "natural": 26.64},
          "B": {"gold": 28.00, "natural": 46.28}}
DEPTH_BANDS = [(1, 2), (3, 3), (4, 6)]


def reference_chain(row) -> list[str]:
    """The gold chain for a case, accounting for the feedback stratum."""
    if getattr(row, "stratum", None) == "FEEDBACK_LOOP" or getattr(row, "is_feedback", False):
        return FEEDBACK_CHAIN
    return CHAIN_NODES[row.derived_label]


# ------------------------------------------------------------------ Task A
def as_list(v) -> list[str]:
    """Coerce a cell to a list of strings.

    Parquet round-trips list columns as numpy arrays, so an isinstance check
    against list alone silently mis-handles every loaded result file.
    """
    if v is None:
        return []
    if isinstance(v, (list, tuple, np.ndarray, pd.Series)):
        return [str(x) for x in v if x is not None]
    if isinstance(v, float) and np.isnan(v):
        return []
    return [str(v)]


def _acc_at_k(true, ranked, k) -> float:
    hits = [t in as_list(r)[:k] for t, r in zip(true, ranked)]
    return float(np.mean(hits)) if hits else float("nan")


def _per_class(true, pred) -> dict:
    out = {}
    for c in CLASSES:
        tp = sum((t == c) and (p == c) for t, p in zip(true, pred))
        fp = sum((t != c) and (p == c) for t, p in zip(true, pred))
        fn = sum((t == c) and (p != c) for t, p in zip(true, pred))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        out[c] = {"n": tp + fn, "precision": prec, "recall": rec, "f1": f1}
    return out


def task_a(df: pd.DataFrame) -> dict:
    """Localisation. df needs: true_label, pred_label, pred_ranked (optional)."""
    true = df.true_label.tolist()
    pred = df.pred_label.tolist()
    ranked = (df.pred_ranked.tolist() if "pred_ranked" in df
              else [[p] for p in pred])

    pc = _per_class(true, pred)
    macro = float(np.mean([v["f1"] for v in pc.values()]))
    return {
        "n": len(df),
        "acc@1": _acc_at_k(true, ranked, 1),
        "acc@3": _acc_at_k(true, ranked, 3),
        "macro_f1": macro,
        "per_class": pc,
    }


# ------------------------------------------------------------------ Task B
def _directional_accuracy(pred: list[str], gold: list[str]) -> float:
    """Fraction of adjacent predicted pairs that keep gold's relative order."""
    pos = {n: i for i, n in enumerate(gold)}
    pairs = [(a, b) for a, b in zip(pred, pred[1:]) if a in pos and b in pos]
    if not pairs:
        return 0.0
    return float(np.mean([pos[a] < pos[b] for a, b in pairs]))


def _path_scores(pred: list[str], gold: list[str]) -> dict:
    ps, gs = set(pred), set(gold)
    inter = len(ps & gs)
    prec = inter / len(ps) if ps else 0.0
    rec = inter / len(gs) if gs else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    f2 = 5 * prec * rec / (4 * prec + rec) if 4 * prec + rec else 0.0
    intermediate = set(gold[1:-1])
    return {
        "path_precision": prec, "path_recall": rec,
        "path_f1": f1, "path_f2": f2,
        "exact_match": float(list(pred) == list(gold)),
        "directional_accuracy": _directional_accuracy(pred, gold),
        "hop_completeness": (len(ps & intermediate) / len(intermediate)
                             if intermediate else 1.0),
    }


def task_b(df: pd.DataFrame) -> dict:
    """Chain reconstruction, on the >= 3 hop subset only."""
    sub = df[df.task == "AB"]
    if sub.empty:
        return {"n": 0}
    rows = [_path_scores(as_list(p), as_list(g))
            for p, g in zip(sub.pred_chain, sub.gold_chain)]
    out = {"n": len(sub)}
    out.update({k: float(np.mean([r[k] for r in rows])) for k in rows[0]})
    return out


def chain_given_label(df: pd.DataFrame) -> dict:
    """Chain quality CONDITIONAL on the label being right.

    Why this exists. The gold chain is a fixed template per label -- the 64
    Task B cases carry only four distinct chains between them -- so naming the
    label hands over the whole chain by lookup. Unconditional Task B scores
    therefore inherit Task A: measured across conditions, the probability of an
    exact chain given a WRONG label is 0-9%.

    Conditioning on a correct label removes that inheritance and isolates what
    is left: given that a condition identified the cause, did it also lay out
    the canonical route to it? That residual varies enormously between
    conditions (13% to 77%), so it is a real signal -- but it is a narrower
    claim than "reconstructs causal chains", and reporting it separately is
    what keeps the narrower claim honest.
    """
    sub = df[df.task == "AB"] if "task" in df else df
    if sub.empty:
        return {"n": 0}
    ok = (sub.pred_label == sub.true_label).to_numpy()
    exact = np.array([set(as_list(p)) == set(as_list(g))
                      for p, g in zip(sub.pred_chain, sub.gold_chain)])
    f1 = np.array([_path_scores(as_list(p), as_list(g))["path_f1"]
                   for p, g in zip(sub.pred_chain, sub.gold_chain)])
    return {
        "n": int(len(sub)), "n_label_correct": int(ok.sum()),
        "exact_given_correct_label": float(exact[ok].mean()) if ok.any() else float("nan"),
        "exact_given_wrong_label": float(exact[~ok].mean()) if (~ok).any() else float("nan"),
        "path_f1_given_correct_label": float(f1[ok].mean()) if ok.any() else float("nan"),
        "n_distinct_gold_chains": int(len({tuple(as_list(g)) for g in sub.gold_chain})),
    }


# ------------------------------------------------- faithfulness / abstention
def fabrication_rate(df: pd.DataFrame) -> dict:
    """For graph conditions this is edge-citation validity.

    For conditions with no graph (EXP-01, EXP-02) the analogue is whether the
    predicted chain uses node types from the declared vocabulary. A model that
    invents a node type has fabricated evidence just as surely.
    """
    invented, total, clean = 0, 0, 0
    for chain in df.pred_chain:
        nodes = as_list(chain)
        if not nodes:
            continue
        bad = [n for n in nodes if n not in VOCAB]
        invented += len(bad)
        total += len(nodes)
        clean += (len(bad) == 0)
    n_with_chain = int(sum(1 for c in df.pred_chain if as_list(c)))
    return {
        "grounding_rate": 1 - invented / total if total else float("nan"),
        "n_invented_nodes": invented,
        "cases_fully_grounded": clean / n_with_chain if n_with_chain else float("nan"),
    }


def abstention(df: pd.DataFrame) -> dict:
    """Precision and recall of the 'insufficient evidence' verdict.

    The gold set contains no AMBIGUOUS cases by construction, so any abstention
    here is a false abstention. Recall becomes meaningful once the ambiguous
    evaluation set is added.
    """
    abst = (df.pred_verdict == "insufficient_evidence")

    # An abstention is CORRECT when the case genuinely has no determinate
    # answer. On the gold set that is never true -- it contains no AMBIGUOUS
    # cases by construction (D-004) -- so precision is 0 whenever the condition
    # abstains at all, and recall is undefined because there are no positives.
    #
    # Reported anyway, with the denominators exposed, because the plan (SS9.5)
    # registers both and because leaving them out would hide that the numbers
    # are structurally determined rather than measured. They become informative
    # only against the 200-case ambiguous set.
    should = (df.true_label == "AMBIGUOUS") if "true_label" in df else abst & False
    tp = int((abst & should).sum())
    fp = int((abst & ~should).sum())
    fn = int((~abst & should).sum())

    prec = tp / (tp + fp) if (tp + fp) else float("nan")
    rec = tp / (tp + fn) if (tp + fn) else float("nan")

    return {"abstention_rate": float(abst.mean()),
            "n_abstained": int(abst.sum()),
            "abstention_precision": prec,
            "abstention_recall": rec,
            "n_should_abstain": int(should.sum()),
            "true_abstentions": tp, "false_abstentions": fp,
            "missed_abstentions": fn,
            "note": ("no AMBIGUOUS cases in this evaluation set, so precision is "
                     "0 by construction and recall is undefined"
                     if not should.any() else "")}


def calibration(df: pd.DataFrame, bins: int = 10) -> dict:
    """Expected calibration error, with the granularity that produced it.

    Equal-width binning is the textbook definition but it is misleading here.
    The model emits only a handful of distinct confidence values (0.70, 0.78,
    0.80, 0.85, 0.90, 0.92, 0.95 across the whole study), so most of the ten
    equal-width bins are empty and the few that are populated dominate. The
    resulting number looks precise and is not.

    Three things are therefore reported together:

      `ece`            equal-width, the comparable textbook figure
      `ece_adaptive`   equal-MASS bins, so every bin carries the same weight
      `n_distinct_confidence` / `n_populated_bins`  the granularity itself

    A large gap between the two ECEs, or a small `n_distinct_confidence`, means
    the calibration figure should be read as indicative rather than precise.
    Self-reported confidence on a seven-value scale cannot support more.
    """
    ok = df.pred_confidence.notna()
    if ok.sum() < 20:
        return {"ece": float("nan"), "n": int(ok.sum())}
    conf = df.loc[ok, "pred_confidence"].to_numpy(float)
    corr = (df.loc[ok, "true_label"] == df.loc[ok, "pred_label"]).to_numpy(float)

    edges = np.linspace(0, 1, bins + 1)
    ece, populated = 0.0, 0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.sum():
            populated += 1
            ece += m.mean() * abs(corr[m].mean() - conf[m].mean())

    # Equal-mass bins: quantile edges, deduplicated because a scale with seven
    # values cannot yield ten distinct quantiles.
    q = np.unique(np.quantile(conf, np.linspace(0, 1, bins + 1)))
    ece_ad = 0.0
    if len(q) > 1:
        idx = np.clip(np.digitize(conf, q[1:-1], right=True), 0, len(q) - 2)
        for b in range(len(q) - 1):
            m = idx == b
            if m.sum():
                ece_ad += m.mean() * abs(corr[m].mean() - conf[m].mean())

    n_distinct = int(len(np.unique(conf)))
    return {"ece": float(ece), "ece_adaptive": float(ece_ad),
            "n": int(ok.sum()),
            "n_distinct_confidence": n_distinct,
            "n_populated_bins": populated,
            "granularity_warning": (
                f"confidence takes only {n_distinct} distinct values; "
                f"{populated} of {bins} equal-width bins are populated. "
                f"Read ECE as indicative."
                if n_distinct <= bins else "")}


# ------------------------------------------------------------------ top level
def evaluate(df: pd.DataFrame) -> dict:
    """Full evaluation of one run. df is one row per gold case."""
    res = {
        "task_a": task_a(df),
        "task_b": task_b(df),
        "faithfulness": fabrication_rate(df),
        "abstention": abstention(df),
        "chain_given_label": chain_given_label(df),
        "calibration": calibration(df),
        "floors": FLOORS,
        "efficiency": {
            "mean_latency_s": float(df.latency_s.mean()),
            "total_tokens": int(df.get("total_tokens", pd.Series([0])).sum()),
            "n_errors": int(df.error.notna().sum()) if "error" in df else 0,
        },
    }
    # Depth-banded accuracy -- required, never aggregate only.
    bands = {}
    for lo, hi in DEPTH_BANDS:
        b = df[df.true_hops.between(lo, hi)]
        if len(b):
            bands[f"{lo}-{hi}"] = {"n": len(b),
                                   "acc@1": task_a(b)["acc@1"]}
    res["depth_bands"] = bands

    if "near_tie" in df and df.near_tie.any():
        nt = df[df.near_tie]
        res["near_tie"] = {"n": len(nt), "acc@1": task_a(nt)["acc@1"]}
    return res


def summary_row(exp_id: str, seed: int, res: dict) -> dict:
    """Flatten to one row for the comparison table."""
    return {
        "exp_id": exp_id, "seed": seed,
        "n_a": res["task_a"]["n"],
        "acc@1": res["task_a"]["acc@1"],
        "acc@3": res["task_a"]["acc@3"],
        "macro_f1": res["task_a"]["macro_f1"],
        "n_b": res["task_b"]["n"],
        "path_f1": res["task_b"].get("path_f1"),
        "exact_match": res["task_b"].get("exact_match"),
        "directional": res["task_b"].get("directional_accuracy"),
        "grounding": res["faithfulness"]["grounding_rate"],
        "abstained": res["abstention"]["n_abstained"],
        "ece": res["calibration"]["ece"],
        "latency_s": res["efficiency"]["mean_latency_s"],
        "tokens": res["efficiency"]["total_tokens"],
        "errors": res["efficiency"]["n_errors"],
    }
