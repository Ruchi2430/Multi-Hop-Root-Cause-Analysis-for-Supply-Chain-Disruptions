"""Omnibus and post-hoc tests across all conditions at once (plan §9.6).

`compare.py` tests two conditions at a time. With seven conditions that is
twenty-one pairwise tests, and correcting them individually (Holm) is
conservative and answers the wrong question first. The plan therefore registers
an omnibus test before any pairwise one:

  **Cochran's Q** — binary outcomes (Task A correct / incorrect) across k
  related conditions. Answers "do these conditions differ at all?" without
  naming which. It is the k-sample generalisation of McNemar, and reduces to
  McNemar exactly when k = 2.

  **Friedman** — continuous per-case measures across k related conditions,
  computed on within-case ranks rather than raw values, so it assumes nothing
  about the distribution. Used here on per-case Task B path F1.

  **Nemenyi** — the post-hoc for Friedman. Compares every pair of mean ranks
  against a critical difference derived from the studentized range, which
  controls the family-wise error rate across all pairs without the
  conservatism of applying Holm to independently-computed tests.

  **Wilcoxon signed-rank** — two conditions on a continuous per-case measure,
  the paired non-parametric counterpart to a paired t-test.

All tests are **paired**: every condition is evaluated on the identical cases,
so the case is the block and only cases present in every condition are used.

Seeded conditions are handled one seed at a time rather than by averaging.
Averaging a per-case binary outcome across seeds produces a fraction, which is
no longer the binary variable Cochran's Q is defined for, and ranking averaged
values would understate the variance Friedman is meant to see.

Usage:
    python -m src.evaluation.omnibus
    python -m src.evaluation.omnibus --exps exp_00,exp_01,exp_02,exp_03,exp_05,exp_06
    python -m src.evaluation.omnibus --seed 42 --wilcoxon exp_02,exp_06
"""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from src.evaluation.metrics import as_list
from src.runner.score import merge

ROOT = Path(__file__).resolve().parents[2]
METRICS = ROOT / "results" / "metrics"

# Conditions whose output depends on the seed. The rest are deterministic and
# their single run is reused for every seed.
SEEDED = {"exp_01", "exp_02", "exp_06", "abl_01", "abl_02", "abl_03",
          "abl_06", "abl_07"}

DEFAULT = ["exp_00", "exp_01", "exp_02", "exp_03", "exp_05", "exp_06"]


# --------------------------------------------------------------- per-case data
def _frame(exp: str, seed: int) -> pd.DataFrame:
    df = merge(exp, seed if exp in SEEDED else 42)
    if "error" in df:
        df = df[df.error.isna()]
    return df.set_index("case_id")


def correct_matrix(exps: list[str], seed: int) -> pd.DataFrame:
    """Binary Task A correctness, cases x conditions, complete cases only."""
    cols = {}
    for e in exps:
        d = _frame(e, seed)
        cols[e] = (d.pred_label == d.true_label).astype(int)
    m = pd.DataFrame(cols)
    return m.dropna().astype(int)


def path_f1_matrix(exps: list[str], seed: int) -> pd.DataFrame:
    """Per-case Task B path F1, cases x conditions, Task-B cases only."""
    cols = {}
    for e in exps:
        d = _frame(e, seed)
        d = d[d.task == "AB"] if "task" in d else d
        # Use the stored gold_chain, exactly as metrics.task_b does, rather
        # than recomputing it: the result rows carry `true_label`, not the
        # `derived_label` that reference_chain expects, and the feedback-stratum
        # special case is already baked into gold_chain at run time.
        vals = {}
        for cid, row in d.iterrows():
            pred, gold = set(as_list(row.pred_chain)), set(as_list(row.gold_chain))
            inter = len(pred & gold)
            pr = inter / len(pred) if pred else 0.0
            rc = inter / len(gold) if gold else 0.0
            vals[cid] = 2 * pr * rc / (pr + rc) if (pr + rc) else 0.0
        cols[e] = pd.Series(vals)
    return pd.DataFrame(cols).dropna()


# --------------------------------------------------------------------- tests
def cochran_q(m: pd.DataFrame) -> dict:
    """Cochran's Q for k related binary samples.

        Q = (k-1) * (k * sum_j(C_j^2) - T^2) / (k*T - sum_i(R_i^2))

    C_j is the column total, R_i the row total, T the grand total. Q is
    chi-square distributed with k-1 degrees of freedom. Rows where every
    condition agrees contribute nothing and are what the denominator removes.
    """
    a = m.to_numpy()
    n, k = a.shape
    C = a.sum(axis=0)
    R = a.sum(axis=1)
    T = a.sum()
    denom = k * T - (R ** 2).sum()
    if denom == 0:                      # every case unanimous across conditions
        return {"Q": 0.0, "df": k - 1, "p_value": 1.0, "n": n, "k": k,
                "note": "all cases unanimous; no discordance to test"}
    Q = (k - 1) * (k * (C ** 2).sum() - T ** 2) / denom
    return {"Q": float(Q), "df": k - 1,
            "p_value": float(stats.chi2.sf(Q, k - 1)), "n": n, "k": k}


def friedman(m: pd.DataFrame) -> dict:
    """Friedman test on within-case ranks of a continuous measure."""
    cols = [m[c].to_numpy() for c in m.columns]
    stat, p = stats.friedmanchisquare(*cols)
    # Mean rank per condition; rank 1 = best, so lower is better.
    ranks = m.rank(axis=1, ascending=False).mean(axis=0)
    return {"chi2": float(stat), "df": m.shape[1] - 1, "p_value": float(p),
            "n": int(m.shape[0]), "k": int(m.shape[1]),
            "mean_ranks": {c: float(v) for c, v in ranks.items()}}


def nemenyi(m: pd.DataFrame, alpha: float = 0.05) -> dict:
    """Nemenyi post-hoc: critical difference on mean ranks.

        CD = q_alpha * sqrt(k(k+1) / 6n)

    where q_alpha is the studentized range statistic at k and infinite degrees
    of freedom, divided by sqrt(2). Two conditions differ if their mean ranks
    differ by at least CD.
    """
    n, k = m.shape
    ranks = m.rank(axis=1, ascending=False).mean(axis=0)
    q = stats.studentized_range.ppf(1 - alpha, k, np.inf) / np.sqrt(2)
    cd = float(q * np.sqrt(k * (k + 1) / (6 * n)))
    pairs = []
    for a, b in itertools.combinations(m.columns, 2):
        diff = abs(ranks[a] - ranks[b])
        pairs.append({"a": a, "b": b, "rank_diff": float(diff),
                      "differs": bool(diff >= cd)})
    return {"critical_difference": cd, "alpha": alpha, "n": n, "k": k,
            "mean_ranks": {c: float(v) for c, v in ranks.items()},
            "pairs": sorted(pairs, key=lambda d: -d["rank_diff"])}


def wilcoxon_pair(m: pd.DataFrame, a: str, b: str) -> dict:
    """Wilcoxon signed-rank on a continuous per-case measure."""
    x, y = m[a].to_numpy(), m[b].to_numpy()
    if np.allclose(x, y):
        return {"a": a, "b": b, "statistic": 0.0, "p_value": 1.0,
                "n": len(x), "note": "identical per-case values"}
    stat, p = stats.wilcoxon(x, y)
    return {"a": a, "b": b, "statistic": float(stat), "p_value": float(p),
            "n": int(len(x)), "median_diff": float(np.median(y - x))}


# --------------------------------------------------------------------- report
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exps", default=",".join(DEFAULT))
    ap.add_argument("--seeds", default="42,43,44")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--wilcoxon", help="two conditions, e.g. exp_02,exp_06")
    args = ap.parse_args()

    exps = [e.strip() for e in args.exps.split(",")]
    seeds = [int(s) for s in args.seeds.split(",")]
    out: dict = {"conditions": exps, "seeds": seeds, "alpha": args.alpha,
                 "per_seed": {}}

    for seed in seeds:
        cm = correct_matrix(exps, seed)
        pm = path_f1_matrix(exps, seed)
        q = cochran_q(cm)
        fr = friedman(pm)
        nm = nemenyi(pm, args.alpha)
        out["per_seed"][str(seed)] = {"cochran_q": q, "friedman": fr,
                                      "nemenyi": nm}

        print(f"\n{'=' * 72}")
        print(f"seed {seed}   {len(exps)} conditions")
        print(f"{'=' * 72}")

        print(f"\nCOCHRAN'S Q  — Task A correctness, {q['n']} paired cases")
        print(f"  Q = {q['Q']:.2f}   df = {q['df']}   p = {q['p_value']:.3g}")
        verdict = ("the conditions are NOT all equivalent"
                   if q["p_value"] < args.alpha else
                   "no detectable difference between conditions")
        print(f"  -> {verdict}")
        if "note" in q:
            print(f"  note: {q['note']}")

        print(f"\nFRIEDMAN  — per-case Task B path F1, {fr['n']} paired cases")
        print(f"  chi2 = {fr['chi2']:.2f}   df = {fr['df']}   "
              f"p = {fr['p_value']:.3g}")
        print(f"  mean ranks (1 = best):")
        for c, v in sorted(fr["mean_ranks"].items(), key=lambda kv: kv[1]):
            print(f"    {c:<10} {v:.2f}")

        print(f"\nNEMENYI post-hoc   critical difference = "
              f"{nm['critical_difference']:.3f} at alpha={args.alpha}")
        sig = [p for p in nm["pairs"] if p["differs"]]
        if not sig:
            print("  no pair differs by more than the critical difference")
        for p in sig:
            print(f"    {p['a']:<10} vs {p['b']:<10} "
                  f"rank diff {p['rank_diff']:.2f}  DIFFERS")
        nd = [p for p in nm["pairs"] if not p["differs"]][:4]
        if nd:
            print(f"  closest non-significant pairs:")
            for p in nd:
                print(f"    {p['a']:<10} vs {p['b']:<10} "
                      f"rank diff {p['rank_diff']:.2f}")

        if args.wilcoxon:
            a, b = [x.strip() for x in args.wilcoxon.split(",")]
            w = wilcoxon_pair(pm, a, b)
            print(f"\nWILCOXON signed-rank  — path F1, {b} vs {a}")
            print(f"  W = {w['statistic']:.1f}   p = {w['p_value']:.3g}"
                  f"   n = {w['n']}")
            if "median_diff" in w:
                print(f"  median per-case difference = {w['median_diff']:+.3f}")
            out["per_seed"][str(seed)]["wilcoxon"] = w

    # Holm across seeds for each omnibus test, so a claim is not made on one run.
    print(f"\n{'=' * 72}\nACROSS SEEDS (Holm-corrected)\n{'=' * 72}")
    for name in ("cochran_q", "friedman"):
        ps = sorted(out["per_seed"][str(s)][name]["p_value"] for s in seeds)
        k = len(ps)
        holm = [min(1.0, (k - i) * p) for i, p in enumerate(ps)]
        allsig = all(p < args.alpha for p in holm)
        print(f"  {name:<12} p = {', '.join(f'{p:.3g}' for p in ps)}")
        print(f"  {'':<12} Holm = {', '.join(f'{p:.3g}' for p in holm)}"
              f"  -> {'significant in every seed' if allsig else 'not significant in every seed'}")

    METRICS.mkdir(parents=True, exist_ok=True)
    path = METRICS / "omnibus.json"
    path.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(f"\nwritten to {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
