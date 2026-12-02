"""Merge the shard files of a completed run and score it.

`run_sharded` merges and scores at the end of its own execution, but a run that
was assembled over several resume passes has no such moment: the last pass only
knows about the shards it touched. Re-invoking `run_sharded` to merge would be
worse than useless, because it would re-run every case that its own shard
layout says is missing.

This does the merge and the evaluation and nothing else. It calls no model.

Usage:
    python -m src.runner.score --exp exp_06 --seed 43
    python -m src.runner.score --exp exp_06 --seed 43 --allow-incomplete
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import pandas as pd

from src.evaluation.metrics import evaluate
from src.runner.run_sharded import METRICS, RAW, _report, _load


def merge(exp: str, seed: int) -> pd.DataFrame:
    paths = sorted(glob.glob(str(RAW / f"{exp}_seed{seed}_shard*.parquet")))
    if not paths:
        # Deterministic conditions (EXP-00, EXP-03, EXP-04) need no API and are
        # written as one file, so there is nothing to shard or merge.
        single = RAW / f"{exp}_seed{seed}.parquet"
        if single.exists():
            return pd.read_parquet(single)
        raise SystemExit(f"no results for {exp} seed {seed}")
    df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)

    # A case can appear twice: once as the failure a spent key produced, and
    # once as the success a later pass produced. Keep the success.
    df["_ok"] = df.error.isna() if "error" in df else True
    df = (df.sort_values("_ok")
            .drop_duplicates("case_id", keep="last")
            .drop(columns="_ok"))
    if "annotation_order" in df:
        df = df.sort_values("annotation_order")
    return df.reset_index(drop=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--expect", type=int, default=100)
    ap.add_argument("--allow-incomplete", action="store_true",
                    help="score a partial run; the result is not reportable")
    args = ap.parse_args()

    df = merge(args.exp, args.seed)
    n_err = int(df.error.notna().sum()) if "error" in df else 0
    usable = len(df) - n_err

    stamps = sorted(df.config_hash.dropna().unique())
    if len(stamps) > 1:
        raise SystemExit(
            f"{args.exp} seed {args.seed} mixes {len(stamps)} config stamps "
            f"{df.config_hash.value_counts().to_dict()} -- see D-015. Restamp "
            f"or rerun the stale shards before scoring.")

    if usable < args.expect and not args.allow_incomplete:
        raise SystemExit(
            f"{args.exp} seed {args.seed}: {usable}/{args.expect} cases usable "
            f"({n_err} errored). Scoring a partial run would report a metric "
            f"over a different case set than the other conditions, which is "
            f"not a comparison. Finish the run, or pass --allow-incomplete to "
            f"inspect it knowing the number is not reportable.")

    merged = RAW / f"{args.exp}_seed{args.seed}.parquet"
    df.to_parquet(merged, index=False)
    print(f"merged {len(df)} rows ({usable} usable) -> {merged}")
    print(f"config {stamps[0]}")

    res = evaluate(df)
    METRICS.mkdir(parents=True, exist_ok=True)
    (METRICS / f"{args.exp}_seed{args.seed}.json").write_text(json.dumps(
        {"meta": {"exp_id": args.exp, "seed": args.seed,
                  "config_hash": stamps[0], "n_errors": n_err,
                  "complete": usable >= args.expect},
         "n_cases": len(df), "metrics": res}, indent=2, default=str))
    _report(args.exp, args.seed, res, df, _load("model"))
    if usable < args.expect:
        print(f"\n*** PARTIAL: {usable}/{args.expect} usable. Not reportable. ***")


if __name__ == "__main__":
    main()
