"""Graph-estimation corpus: disruption cases plus non-disruption controls.

The retrieval pool contains only disruption cases, because that is what EXP-02
retrieves over. Estimating causal edges from it alone is invalid: every case
carries the outcome, so P(ExtendedStockout) = 1, every lift into the terminal
node is exactly 1, and the edges that traversal depends on are silently
discarded.

That is selection on the dependent variable. Whether early depletion leads to
an extended stockout cannot be established from a sample in which every case
already has an extended stockout. Answering it requires cases where the cause
occurred and the outcome did not.

This module therefore assembles a mixed corpus:

    disruption cases   - the same population the pool is drawn from
    control cases      - store-product-days that are NOT disruption-grade

Both exclude every evaluation case. The control share is fixed in advance
rather than tuned, and is recorded in the graph manifest so the base rate
behind every lift estimate is explicit.

Run:  python -m src.graph.corpus
Out:  data/processed/graph_corpus.parquet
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
GOLD = ROOT / "data" / "processed" / "gold_200.parquet"
OUT = ROOT / "data" / "processed" / "graph_corpus.parquet"

N_DISRUPTION = 20_000
N_CONTROL = 20_000          # 1:1; the base rate is recorded, not tuned
SEED = 42

KEEP = ["case_id", "store_id", "product_id", "city_id", "dt", "onset",
        "oos_hours", "midday_restock", "pre_rate", "discount",
        "activity_flag", "holiday_flag", "precpt", "avg_temperature",
        "rate_z", "precpt_z", "oos_freq_7d", "own_mean_rate", "own_p90_oos",
        "prev_oos_hours", "derived_label", "is_disruption", "is_feedback"]


def main() -> None:
    th = yaml.safe_load((ROOT / "config" / "thresholds.yaml").read_text(encoding="utf-8"))
    gold_ids = set(pd.read_parquet(GOLD).case_id)

    print("Extracting and labelling 4.5M rows...")
    df = label(build_features(), th)
    df = df[~df.case_id.isin(gold_ids)]

    disrupted = df[df.is_disruption & (df.derived_label != "AMBIGUOUS")]
    controls = df[~df.is_disruption]
    print(f"  disruption-grade available : {len(disrupted):,}")
    print(f"  controls available         : {len(controls):,}")

    a = disrupted.sample(min(N_DISRUPTION, len(disrupted)), random_state=SEED)
    b = controls.sample(min(N_CONTROL, len(controls)), random_state=SEED)
    corpus = pd.concat([a, b]).sample(frac=1, random_state=SEED).reset_index(drop=True)
    corpus = corpus[[c for c in KEEP if c in corpus.columns]]

    assert not (set(corpus.case_id) & gold_ids), "LEAKAGE: gold case in graph corpus"
    corpus.to_parquet(OUT, index=False)

    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()[:16]
    (OUT.parent / "graph_corpus_manifest.json").write_text(json.dumps({
        "n": len(corpus), "seed": SEED, "sha256_16": digest,
        "n_disruption": int(corpus.is_disruption.sum()),
        "n_control": int((~corpus.is_disruption).sum()),
        "disruption_share": float(corpus.is_disruption.mean()),
        "excluded_gold_cases": len(gold_ids),
        "note": "Controls are required to estimate edges into the outcome; "
                "a disruption-only sample selects on the dependent variable.",
    }, indent=2))

    print(f"\nwritten {OUT}")
    print(f"  {len(corpus):,} cases  "
          f"({int(corpus.is_disruption.sum()):,} disruption / "
          f"{int((~corpus.is_disruption).sum()):,} control)")
    print(f"  SHA256[:16] = {digest}")


if __name__ == "__main__":
    main()
