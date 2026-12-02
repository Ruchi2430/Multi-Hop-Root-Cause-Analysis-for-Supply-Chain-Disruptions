"""Aggregate one experiment across its seeds into a reportable result.

A single seed is one draw, not a result. `config/model.yaml` declares three, so
the reportable figure for a generative condition is the mean across seeds with
its spread, and the thesis needs the spread as much as the mean: it is the only
evidence of how stable the condition is.

Two things are computed that a per-seed report cannot show:

**Spread across seeds.** Mean, sd and range for each headline metric. With
`temperature: 0.0` a sceptical reader expects sd = 0; where it is not, that is
a finding about the provider rather than about the method, and it belongs in
the limitations chapter with a number attached.

**Per-case seed agreement.** How often the seeds agree on a case, and what the
majority vote would score. Unanimity is the honest measure of determinism, and
the gap between the mean seed and the majority vote says whether the variance
is noise that cancels or disagreement that compounds.

Usage:
    python -m src.evaluation.aggregate --exp exp_01
    python -m src.evaluation.aggregate --exp exp_01 --seeds 42,43,44
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from src.evaluation.metrics import evaluate
from src.runner.score import merge

ROOT = Path(__file__).resolve().parents[2]
METRICS = ROOT / "results" / "metrics"

# (label, path into the metrics dict, is it a percentage)
HEADLINE = [
    ("acc@1", ("task_a", "acc@1"), True),
    ("acc@3", ("task_a", "acc@3"), True),
    ("macro F1", ("task_a", "macro_f1"), False),
    ("path F1", ("task_b", "path_f1"), False),
    ("exact match", ("task_b", "exact_match"), True),
    ("directional", ("task_b", "directional_accuracy"), False),
    ("hop completeness", ("task_b", "hop_completeness"), False),
    ("grounding rate", ("faithfulness", "grounding_rate"), False),
    ("invented nodes", ("faithfulness", "n_invented_nodes"), False),
    ("ECE", ("calibration", "ece"), False),
]


def dig(d: dict, path: tuple):
    for k in path:
        d = d[k]
    return d


def load_seeds(exp: str, seeds: list[int], expect: int) -> dict[int, pd.DataFrame]:
    out, bad = {}, []
    for s in seeds:
        try:
            df = merge(exp, s)
        except SystemExit:
            bad.append(f"seed {s}: no shard files")
            continue
        usable = int(df.error.isna().sum()) if "error" in df else len(df)
        if usable < expect:
            bad.append(f"seed {s}: only {usable}/{expect} usable")
            continue
        out[s] = df
    if bad:
        raise SystemExit(
            f"{exp} cannot be aggregated:\n  " + "\n  ".join(bad) +
            "\n\nA mean over seeds that cover different case sets is not a "
            "mean. Finish the runs first.")
    return out


def seed_agreement(frames: dict[int, pd.DataFrame]) -> dict:
    """How often the seeds produce the same top-1 root cause for a case."""
    seeds = sorted(frames)
    wide = pd.DataFrame({s: frames[s].set_index("case_id").pred_label
                         for s in seeds}).dropna()
    truth = frames[seeds[0]].set_index("case_id").true_label.reindex(wide.index)

    n_uni = int((wide.nunique(axis=1) == 1).sum())
    votes, vote_correct = [], 0
    for cid, row in wide.iterrows():
        top, cnt = Counter(row).most_common(1)[0]
        votes.append(top)
        vote_correct += int(top == truth.loc[cid])

    # Where the seeds disagree, does any seed get it right?
    split = wide[wide.nunique(axis=1) > 1]
    recoverable = sum(
        int(truth.loc[cid] in set(row))
        for cid, row in split.iterrows())

    return {
        "n_cases": int(len(wide)),
        "n_seeds": len(seeds),
        "unanimous": n_uni,
        "unanimous_pct": round(100 * n_uni / len(wide), 2),
        "split": int(len(split)),
        "majority_vote_acc": round(100 * vote_correct / len(wide), 2),
        "split_cases_any_seed_correct": recoverable,
    }


def per_class_across(per_seed: dict, seeds: list[int]) -> pd.DataFrame:
    """Mean precision/recall/F1 per class over seeds, with the F1 spread.

    The per-class view is where a headline average hides the real behaviour:
    a condition can gain overall accuracy while collapsing on one class, and
    the thesis argues from exactly that pattern.
    """
    classes = sorted(per_seed[seeds[0]]["task_a"]["per_class"])
    rows = []
    for c in classes:
        recs = [per_seed[s]["task_a"]["per_class"][c] for s in seeds]
        f1 = [r["f1"] for r in recs]
        rows.append({
            "class": c, "n": recs[0]["n"],
            "precision": float(np.mean([r["precision"] for r in recs])),
            "recall": float(np.mean([r["recall"] for r in recs])),
            "f1": float(np.mean(f1)),
            "f1_sd": float(np.std(f1, ddof=1)) if len(f1) > 1 else 0.0,
        })
    return pd.DataFrame(rows).sort_values("f1", ascending=False)


def depth_across(per_seed: dict, seeds: list[int]) -> pd.DataFrame:
    bands = list(per_seed[seeds[0]]["depth_bands"])
    rows = []
    for b in bands:
        recs = [per_seed[s]["depth_bands"][b] for s in seeds]
        acc = [100 * r["acc@1"] for r in recs]
        rows.append({"band": b, "n": recs[0]["n"],
                     "acc@1": float(np.mean(acc)),
                     "sd": float(np.std(acc, ddof=1)) if len(acc) > 1 else 0.0})
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    ap.add_argument("--seeds", default="42,43,44")
    ap.add_argument("--expect", type=int, default=100)
    args = ap.parse_args()

    seeds = [int(x) for x in args.seeds.split(",")]
    frames = load_seeds(args.exp, seeds, args.expect)
    per_seed = {s: evaluate(df) for s, df in frames.items()}

    print(f"\n{'=' * 72}")
    print(f"{args.exp}  aggregated over seeds {seeds}  n={args.expect} cases each")
    print(f"{'=' * 72}\n")

    hdr = f"{'metric':<20}" + "".join(f"{('seed ' + str(s)):>10}" for s in seeds)
    print(hdr + f"{'mean':>10}{'sd':>8}{'range':>9}")
    print("-" * len(hdr + f"{'mean':>10}{'sd':>8}{'range':>9}"))

    table = {}
    for label, path, pct in HEADLINE:
        vals = [dig(per_seed[s], path) for s in seeds]
        scale = 100 if pct else 1
        v = [x * scale for x in vals]
        mean, sd = float(np.mean(v)), float(np.std(v, ddof=1)) if len(v) > 1 else 0.0
        fmt = (lambda x: f"{x:>10.2f}") if pct or max(v) > 3 else (lambda x: f"{x:>10.3f}")
        row = "".join(fmt(x) for x in v)
        print(f"{label:<20}{row}{mean:>10.2f}{sd:>8.3f}{max(v) - min(v):>9.2f}")
        table[label] = {"per_seed": dict(zip(map(str, seeds), v)),
                        "mean": round(mean, 4), "sd": round(sd, 4),
                        "range": round(max(v) - min(v), 4)}

    pc = per_class_across(per_seed, seeds)
    print("\nPER CLASS (mean over seeds, sorted by F1)")
    print(f"  {'class':<26}{'n':>4}{'P':>8}{'R':>8}{'F1':>8}{'F1 sd':>8}")
    for r in pc.itertuples():
        print(f"  {r._1:<26}{r.n:>4}{r.precision:>8.3f}{r.recall:>8.3f}"
              f"{r.f1:>8.3f}{r.f1_sd:>8.3f}")

    db = depth_across(per_seed, seeds)
    print("\nDEPTH BANDS (mean over seeds)")
    for r in db.itertuples():
        print(f"  {r.band:<10} hops  n={r.n:>3}  acc@1={r._3:>6.2f}%  sd={r.sd:.2f}")

    agree = seed_agreement(frames)
    print(f"\nSEED AGREEMENT (Task A top-1)")
    print(f"  cases compared            {agree['n_cases']}")
    print(f"  unanimous across {agree['n_seeds']} seeds   {agree['unanimous']} "
          f"({agree['unanimous_pct']}%)")
    print(f"  seeds disagree            {agree['split']}")
    print(f"  majority-vote acc@1       {agree['majority_vote_acc']}%")
    print(f"  of the split cases, at least one seed correct: "
          f"{agree['split_cases_any_seed_correct']}/{agree['split']}")
    if agree["unanimous_pct"] < 100:
        print(f"\n  NOTE: temperature is 0.0 and the seed is passed to the API, "
              f"so\n  {agree['split']} split cases are provider "
              f"non-determinism, not method variance.")

    out = METRICS / f"{args.exp}_aggregate.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(
        {"exp_id": args.exp, "seeds": seeds, "n_cases": args.expect,
         "headline": table, "seed_agreement": agree,
         "per_class": pc.to_dict("records"),
         "depth_bands": db.to_dict("records"),
         "per_seed_full": per_seed}, indent=2, default=str))
    print(f"\nwritten to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
