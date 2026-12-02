"""Rewrite the provenance stamp on stored result rows (D-015).

Scoping `config_hash` to output-affecting configuration changed its value, so
runs that were in flight at the time hold shards under the old raw-text stamp
and shards under the new scoped one. Merging those is refused by design.

Restamping is the right remedy only when the configuration difference behind
the two stamps could not have changed a model output. That is a judgement this
module cannot make, so it is required as an argument: the caller names the old
and the new value explicitly, and the tool reports exactly which files and how
many rows it touched. It never guesses a mapping and never runs over every file
by default.

Usage:
    python -m src.core.restamp --from acdee4a7772f --to 9cf9cd75fd9f \
        --glob "results/raw/exp_06_seed4*.parquet" --reason "D-015 infra-only"
    python -m src.core.restamp ... --apply        # without this it is a dry run
"""
from __future__ import annotations

import argparse
import glob as globmod
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "results" / "provenance_restamps.jsonl"


def restamp(paths: list[Path], old: str, new: str, reason: str,
            apply: bool) -> list[dict]:
    """Replace `old` with `new` in the config_hash column of each file."""
    report = []
    for p in paths:
        df = pd.read_parquet(p)
        if "config_hash" not in df:
            report.append({"file": p.name, "rows": 0, "note": "no config_hash"})
            continue
        counts = df.config_hash.value_counts().to_dict()
        n = int((df.config_hash == old).sum())
        other = {k: v for k, v in counts.items() if k not in (old, new)}
        if other:
            # A third value means the assumption behind the restamp does not
            # hold for this file: some rows came from a configuration neither
            # the caller nor this tool has accounted for.
            report.append({"file": p.name, "rows": 0,
                           "note": f"REFUSED, unexpected stamps {other}"})
            continue
        if n and apply:
            df.loc[df.config_hash == old, "config_hash"] = new
            df["config_hash_original"] = df.get(
                "config_hash_original", pd.Series(old, index=df.index))
            df.to_parquet(p, index=False)
        report.append({"file": p.name, "rows": n, "note": dict(counts)})
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="old", required=True)
    ap.add_argument("--to", dest="new", required=True)
    ap.add_argument("--glob", required=True,
                    help="which result files to touch; no default on purpose")
    ap.add_argument("--reason", required=True,
                    help="decision id and justification, recorded in the ledger")
    ap.add_argument("--apply", action="store_true",
                    help="without this nothing is written")
    args = ap.parse_args()

    if args.old == args.new:
        raise SystemExit("--from and --to are the same value")

    paths = sorted(Path(p) for p in globmod.glob(str(ROOT / args.glob)))
    if not paths:
        raise SystemExit(f"no files matched {args.glob}")

    report = restamp(paths, args.old, args.new, args.reason, args.apply)
    total = sum(r["rows"] for r in report)
    mode = "APPLIED" if args.apply else "DRY RUN"

    print(f"\n{mode}  {args.old} -> {args.new}")
    print(f"reason: {args.reason}\n")
    for r in report:
        print(f"  {r['file']:<40} {r['rows']:>4} rows   {r['note']}")
    print(f"\n  {total} rows across {len(paths)} files")
    if not args.apply:
        print("  nothing written; rerun with --apply")
        return

    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({
            "at": datetime.now(timezone.utc).isoformat(),
            "from": args.old, "to": args.new, "reason": args.reason,
            "glob": args.glob, "rows": total,
            "files": [r for r in report if r["rows"]]}) + "\n")
    print(f"  recorded in {LEDGER.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
