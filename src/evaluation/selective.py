"""Selective prediction: what the framework is worth when it may decline.

The headline comparison scores every condition on every case, which assumes a
deployment that must answer everything. Triage does not work that way. A planner
reviewing stockouts wants the cases a system is confident about routed
automatically and the rest sent to a person, and the question that matters is
then not "how accurate overall" but **"how accurate on the part it will
actually answer, and how much does it answer?"**

That is the risk-coverage trade-off. A condition whose confidence carries
information can trade coverage for accuracy; one whose confidence is noise
cannot, and its curve stays flat no matter where the threshold is set. The
comparison is therefore not about which condition scores higher overall but
about which has a usable confidence signal at all.

Two summary numbers:

  **AURC** -- area under the risk-coverage curve, risk being 1 - accuracy over
  the covered subset. Lower is better. It summarises the whole curve rather
  than one arbitrary threshold.

  **Coverage at target accuracy** -- the share of cases a condition can answer
  while holding a required accuracy. This is the number a deployment decision
  actually needs.

Every condition is scored on the **same** cases at each threshold: the subset is
chosen by the condition under test, and the baselines are measured on that same
subset, so the comparison stays paired.

Usage:
    python -m src.evaluation.selective
    python -m src.evaluation.selective --exp exp_06 --against exp_03,exp_02
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.runner.score import merge

ROOT = Path(__file__).resolve().parents[2]
METRICS = ROOT / "results" / "metrics"

SEEDED = {"exp_01", "exp_02", "exp_06", "abl_01", "abl_02", "abl_03",
          "abl_06", "abl_07"}


def _frame(exp: str, seed: int) -> pd.DataFrame:
    d = merge(exp, seed if exp in SEEDED else 42)
    if "error" in d:
        d = d[d.error.isna()]
    return d.set_index("case_id")


def risk_coverage(exp: str, against: list[str], seed: int) -> dict:
    """Sweep the confidence threshold and score everyone on the same subset."""
    d = _frame(exp, seed)
    others = {o: _frame(o, seed) for o in against}

    conf = d.pred_confidence
    ok = (d.pred_label == d.true_label)
    # A case with no confidence cannot be ranked, so it is never covered.
    conf = conf.fillna(-np.inf)

    pts = []
    for thr in sorted(set(np.round(np.arange(0.0, 1.001, 0.01), 2))):
        sel = conf >= thr
        n = int(sel.sum())
        if n == 0:
            continue
        row = {"threshold": float(thr), "n": n,
               "coverage": float(sel.mean()),
               "accuracy": float(ok[sel].mean()),
               "risk": float(1 - ok[sel].mean())}
        for o, do in others.items():
            oo = (do.pred_label.reindex(d.index) == d.true_label)
            row[f"acc_{o}"] = float(oo[sel].mean())
        pts.append(row)

    # AURC by the trapezoid rule over coverage, from full coverage downwards.
    df = pd.DataFrame(pts).sort_values("coverage")
    aurc = float(np.trapz(df.risk, df.coverage) / (df.coverage.max() -
                                                   df.coverage.min())) \
        if len(df) > 1 and df.coverage.max() > df.coverage.min() else float("nan")

    return {"exp": exp, "seed": seed, "points": pts, "aurc": aurc,
            "full_coverage_accuracy": float(ok.mean()),
            "n_cases": int(len(d))}


def coverage_at(points: list[dict], target: float) -> dict | None:
    """The most coverage available while holding `target` accuracy."""
    good = [p for p in points if p["accuracy"] >= target]
    if not good:
        return None
    best = max(good, key=lambda p: p["coverage"])
    return {"target": target, "coverage": best["coverage"],
            "accuracy": best["accuracy"], "threshold": best["threshold"],
            "n": best["n"]}


def monotonicity(points: list[dict], key: str = "accuracy") -> float:
    """Spearman correlation of threshold with accuracy.

    This is the property that actually matters. A confidence signal is useful
    when raising the bar raises accuracy; a flat or negative correlation means
    the numbers are decoration and no threshold can be trusted.
    """
    df = pd.DataFrame(points)
    if df[key].nunique() < 2:
        return float("nan")
    return float(df["threshold"].corr(df[key], method="spearman"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", default="exp_06")
    ap.add_argument("--against", default="exp_03,exp_02,exp_01")
    ap.add_argument("--seeds", default="42,43,44")
    ap.add_argument("--targets", default="0.90,0.95")
    args = ap.parse_args()

    against = [a.strip() for a in args.against.split(",")]
    seeds = [int(s) for s in args.seeds.split(",")]
    targets = [float(t) for t in args.targets.split(",")]

    out = {"exp": args.exp, "against": against, "seeds": seeds, "per_seed": {}}

    for seed in seeds:
        rc = risk_coverage(args.exp, against, seed)
        out["per_seed"][str(seed)] = rc
        pts = rc["points"]

        print(f"\n{'=' * 74}")
        print(f"SELECTIVE PREDICTION   {args.exp}  seed {seed}  "
              f"n = {rc['n_cases']}")
        print(f"{'=' * 74}\n")
        hdr = (f"{'conf >=':>8}{'coverage':>10}{args.exp:>10}" +
               "".join(f"{o:>10}" for o in against))
        print(hdr + "    (all scored on the SAME covered cases)")
        print("-" * len(hdr))
        for thr in (0.0, 0.75, 0.85, 0.90, 0.95):
            p = next((q for q in pts if abs(q["threshold"] - thr) < 1e-9), None)
            if not p or p["n"] < 5:
                continue
            line = (f"{thr:>8.2f}{100*p['coverage']:>9.0f}%"
                    f"{100*p['accuracy']:>9.1f}%")
            line += "".join(f"{100*p[f'acc_{o}']:>9.1f}%" for o in against)
            print(line)

        print(f"\n  AURC (lower is better)         {rc['aurc']:.4f}")
        m = monotonicity(pts)
        print(f"  confidence-accuracy Spearman   {m:+.3f}", end="")
        print("   <- informative" if m > 0.3 else
              "   <- flat: confidence carries little information")
        for t in targets:
            c = coverage_at(pts, t)
            if c:
                print(f"  coverage at >= {100*t:.0f}% accuracy      "
                      f"{100*c['coverage']:.0f}% of cases "
                      f"(n={c['n']}, threshold {c['threshold']:.2f})")
            else:
                print(f"  coverage at >= {100*t:.0f}% accuracy      "
                      f"not reachable at any threshold")

    # Compare the shape of the curve against each baseline, across seeds.
    print(f"\n{'=' * 74}\nIS THE CONFIDENCE SIGNAL INFORMATIVE?\n{'=' * 74}")
    print("  Spearman correlation between threshold and accuracy on the")
    print("  covered subset. The baselines are re-scored on the same subsets,")
    print("  so a flat line means THEIR accuracy does not improve where this")
    print("  condition is confident.\n")
    print(f"  {'condition':<12}" + "".join(f"{('seed '+str(s)):>10}" for s in seeds))
    for cond in [args.exp] + against:
        key = "accuracy" if cond == args.exp else f"acc_{cond}"
        row = f"  {cond:<12}"
        for s in seeds:
            row += f"{monotonicity(out['per_seed'][str(s)]['points'], key):>10.3f}"
        print(row)

    METRICS.mkdir(parents=True, exist_ok=True)
    (METRICS / "selective.json").write_text(
        json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(f"\nwritten to results/metrics/selective.json")


if __name__ == "__main__":
    main()
