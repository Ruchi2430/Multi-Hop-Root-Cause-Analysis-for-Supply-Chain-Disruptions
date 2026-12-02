"""Paired comparison of two conditions on the same cases.

Both conditions are scored on the identical gold set, so the comparison is
paired and the paired test is the correct one: it conditions on the cases where
the two disagree and ignores the cases where both are right or both are wrong.
An unpaired test on the same data would throw that structure away and lose
power.

McNemar is reported in its **exact** form, a two-sided binomial test on the
discordant pairs, rather than the chi-square approximation. With 100 cases the
discordant count is often small and sometimes has a zero cell, where the
approximation is unreliable and the exact test is not.

Because the effect a reader cares about is the size of the difference and not
only its sign, a bootstrap confidence interval on the accuracy difference is
reported alongside. Resampling is over cases, paired, so the interval respects
the same structure as the test.

Usage:
    python -m src.evaluation.compare --a exp_00 --b exp_01 --seed 42
    python -m src.evaluation.compare --a exp_00 --b exp_01 --seeds 42,43,44
"""
from __future__ import annotations

import argparse
from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats

from src.runner.score import merge

BOOT = 10_000
RNG_SEED = 20260928        # fixed so the interval is reproducible


def correctness(exp: str, seed: int) -> pd.Series:
    """1/0 per case for Task A top-1, indexed by case_id."""
    df = merge(exp, seed)
    if "error" in df:
        df = df[df.error.isna()]
    return (df.set_index("case_id").pred_label
            == df.set_index("case_id").true_label).astype(int)


def mcnemar_exact(a: pd.Series, b: pd.Series) -> dict:
    """b relative to a. 'fixes' = a wrong, b right."""
    idx = a.index.intersection(b.index)
    a, b = a.loc[idx], b.loc[idx]
    fixes = int(((a == 0) & (b == 1)).sum())
    breaks = int(((a == 1) & (b == 0)).sum())
    n_disc = fixes + breaks
    # Two-sided exact binomial on the discordant pairs under H0: p = 0.5.
    p = stats.binomtest(fixes, n_disc, 0.5).pvalue if n_disc else 1.0
    return {"n": len(idx), "acc_a": float(a.mean()), "acc_b": float(b.mean()),
            "fixes": fixes, "breaks": breaks, "discordant": n_disc,
            "p_value": float(p)}


def bootstrap_diff(a: pd.Series, b: pd.Series, n_boot: int = BOOT) -> dict:
    idx = a.index.intersection(b.index)
    d = (b.loc[idx] - a.loc[idx]).to_numpy()
    rng = np.random.default_rng(RNG_SEED)
    draws = rng.choice(d, size=(n_boot, len(d)), replace=True).mean(axis=1)
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return {"diff": float(d.mean()), "ci_low": float(lo), "ci_high": float(hi)}


def min_detectable_effect(n_discordant: int, alpha: float = 0.05) -> dict:
    """The smallest difference this comparison could have detected.

    A null result means one of two very different things: the effect is absent,
    or the study could not have seen it. Reporting "not significant" without
    this number invites the reader to assume the first.

    McNemar is a binomial test on the discordant pairs, so what limits
    detection is how often the two conditions disagree -- not the sample size.
    With b discordant pairs this finds the smallest split that would reach
    significance, and expresses the gap it implies.
    """
    if n_discordant < 2:
        return {"n_discordant": n_discordant, "mde_pp": float("nan"),
                "note": "too few discordant pairs to detect any effect"}
    b = n_discordant
    for k in range(b // 2 + 1, b + 1):
        if stats.binomtest(k, b, 0.5).pvalue < alpha:
            return {"n_discordant": b, "min_significant_split": f"{k}/{b}",
                    "mde_pp": float(100 * (2 * k - b) / b)}
    return {"n_discordant": b, "mde_pp": float("nan"),
            "note": f"no split of {b} discordant pairs reaches p < {alpha}"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True, help="baseline condition")
    ap.add_argument("--b", required=True, help="condition under test")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--seeds", help="e.g. 42,43,44; averaged and reported per seed")
    ap.add_argument("--alpha", type=float, default=0.05)
    args = ap.parse_args()

    if not (args.seed or args.seeds):
        raise SystemExit("give --seed or --seeds")
    seeds = ([args.seed] if args.seed
             else [int(x) for x in args.seeds.split(",")])

    print(f"\n{'=' * 70}")
    print(f"{args.b} vs {args.a}   Task A acc@1, paired on case_id")
    print(f"{'=' * 70}\n")

    rows = []
    for s in seeds:
        # A deterministic condition has one run; reuse it against every seed.
        a = correctness(args.a, s if _has(args.a, s) else 42)
        b = correctness(args.b, s)
        m = mcnemar_exact(a, b)
        c = bootstrap_diff(a, b)
        rows.append({**m, **c, "seed": s})
        print(f"seed {s}   n={m['n']}")
        print(f"  {args.a:<10} {100*m['acc_a']:6.2f}%     "
              f"{args.b:<10} {100*m['acc_b']:6.2f}%")
        print(f"  fixes {m['fixes']:>3}   breaks {m['breaks']:>3}   "
              f"discordant {m['discordant']:>3}")
        print(f"  difference {100*c['diff']:+.2f} pp  "
              f"95% CI [{100*c['ci_low']:+.2f}, {100*c['ci_high']:+.2f}]")
        verdict = "significant" if m["p_value"] < args.alpha else "NOT significant"
        print(f"  McNemar exact p = {m['p_value']:.3g}   -> {verdict} "
              f"at alpha={args.alpha}")
        if verdict.startswith("NOT"):
            # A null is only interpretable beside what could have been seen.
            mde = min_detectable_effect(m["discordant"], args.alpha)
            if mde.get("mde_pp") == mde.get("mde_pp"):          # not NaN
                print(f"  minimum detectable effect on these "
                      f"{mde['n_discordant']} discordant pairs: "
                      f"{mde['mde_pp']:.1f} pp of the discordant set "
                      f"({mde['min_significant_split']} needed for p<{args.alpha})")
                print("  -> a smaller true effect could not have been detected; "
                      "this is not evidence of no difference")
            else:
                print(f"  {mde.get('note', '')}")
        print()

    if len(rows) > 1:
        df = pd.DataFrame(rows)
        print(f"{'-' * 70}")
        print(f"across {len(rows)} seeds")
        print(f"  {args.a} acc@1   {100*df.acc_a.mean():.2f}% "
              f"(sd {100*df.acc_a.std(ddof=1):.2f})")
        print(f"  {args.b} acc@1   {100*df.acc_b.mean():.2f}% "
              f"(sd {100*df.acc_b.std(ddof=1):.2f})")
        print(f"  mean difference  {100*df['diff'].mean():+.2f} pp")
        print(f"  p-values         {', '.join(f'{p:.3g}' for p in df.p_value)}")
        # Holm-Bonferroni across the seeds of this one comparison.
        ordered = sorted(df.p_value)
        k = len(ordered)
        holm = [min(1.0, (k - i) * p) for i, p in enumerate(ordered)]
        print(f"  Holm-adjusted    {', '.join(f'{p:.3g}' for p in holm)}")
        if all(p < args.alpha for p in holm):
            print(f"  -> significant at alpha={args.alpha} in every seed "
                  f"after Holm correction")
        elif any(p < args.alpha for p in holm):
            print(f"  -> significant in some but not all seeds; report as such")
        else:
            print(f"  -> not significant after correction")


def _has(exp: str, seed: int) -> bool:
    try:
        merge(exp, seed)
        return True
    except SystemExit:
        return False


if __name__ == "__main__":
    main()
