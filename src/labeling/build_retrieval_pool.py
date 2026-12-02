"""Build the retrieval pool used by EXP-02 (similarity baseline).

Leakage discipline [D-005]: the pool excludes every case in the gold
evaluation set. EXP-02 must retrieve neighbours from data the system is
allowed to have seen, exactly as the graph conditions do.

Run:  python -m src.labeling.build_retrieval_pool
Out:  data/processed/retrieval_pool.parquet   (20,000 labelled cases)
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src.labeling.build_gold_200 import build_features, label

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "processed" / "retrieval_pool.parquet"
GOLD = ROOT / "data" / "processed" / "gold_200.parquet"
POOL_N = 20_000
SEED = 42


def main() -> None:
    th = yaml.safe_load((ROOT / "config" / "thresholds.yaml").read_text(encoding="utf-8"))
    gold_ids = set(pd.read_parquet(GOLD).case_id)

    print("Extracting and labelling...")
    df = label(build_features(), th)
    pool = df[df.is_disruption & (df.derived_label != "AMBIGUOUS")].copy()
    pool["stratum"] = np.where(pool.is_feedback, "FEEDBACK_LOOP", pool.derived_label)

    before = len(pool)
    pool = pool[~pool.case_id.isin(gold_ids)]
    print(f"  attributable {before:,} -> {len(pool):,} after removing "
          f"{before - len(pool)} gold cases")
    assert not (set(pool.case_id) & gold_ids), "LEAKAGE: gold case in retrieval pool"

    # Proportional sample across strata so the pool mirrors the real distribution.
    share = pool.stratum.value_counts(normalize=True)
    parts = []
    for stratum, frac in share.items():
        n = max(50, int(round(frac * POOL_N)))
        s = pool[pool.stratum == stratum]
        parts.append(s.sample(min(n, len(s)), random_state=SEED))
    out = pd.concat(parts).sample(frac=1, random_state=SEED).reset_index(drop=True)

    # Deviation features are required by EXP-03: absolute covariates were
    # measured not to discriminate between causes (0.911 / 0.911 / 0.916),
    # so a statistical baseline needs the entity-relative versions.
    keep = ["case_id", "store_id", "product_id", "city_id", "dt", "onset",
            "oos_hours", "midday_restock", "pre_rate", "discount",
            "activity_flag", "holiday_flag", "precpt", "avg_temperature",
            "rate_z", "precpt_z", "oos_freq_7d", "own_mean_rate", "own_p90_oos",
            "derived_label", "stratum", "hops", "task", "is_feedback"]
    out = out[keep]
    out.to_parquet(OUT, index=False)

    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()[:16]
    (OUT.parent / "retrieval_pool_manifest.json").write_text(json.dumps({
        "n": len(out), "seed": SEED, "sha256_16": digest,
        "excluded_gold_cases": len(gold_ids),
        "strata": out.stratum.value_counts().to_dict(),
    }, indent=2))

    print(f"\nWritten {OUT}  ({len(out):,} cases)")
    print(out.stratum.value_counts().to_string())
    print(f"\nSHA256[:16] = {digest}")


if __name__ == "__main__":
    main()
