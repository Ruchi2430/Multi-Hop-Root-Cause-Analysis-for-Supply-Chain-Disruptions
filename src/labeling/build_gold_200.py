"""Build the 200-case gold evaluation set.

Governed by DECISION_LOG.md:
  D-001  frozen attribution thresholds
  D-002  REPLENISHMENT_FAILURE / LATE_REPLENISHMENT split
  D-003  chain-depth assignment, Task A / Task B
  D-007  200 cases, stratified by class AND depth
  D-010  >= 40 cases from the held-out final month

Output: data/processed/gold_200.parquet  (+ .xlsx for inspection)

Run:  python -m src.labeling.build_gold_200
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import yaml

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "datasets" / "train.parquet"
OUT_DIR = ROOT / "data" / "processed"
CFG = ROOT / "config" / "thresholds.yaml"

# Trading window. The dataset's own `stock_hour6_22_cnt` column counts hours
# 6..21 inclusive -- verified to match slice [6:22] on 100% of 200,000 sampled
# rows, and its observed maximum of 16 confirms a 16-hour window.
# Hour 22 carries 0.004 mean sales at a 96% stockout rate: it is post-closing,
# not a trading hour. Using [6:23] produced spurious "restock" transitions.
OPEN_H, CLOSE_H = 6, 22
HOURS = np.arange(24)
SEED = 42

# --- D-007 strata -----------------------------------------------------------
STRATA = {
    "CHRONIC_UNDERSTOCK":        25,
    "REPLENISHMENT_FAILURE":     25,   # non-feedback only
    "LATE_REPLENISHMENT":        25,   # non-feedback only
    "DEMAND_SURGE_UNEXPLAINED":  35,
    "DEMAND_SURGE_WEATHER":      35,
    "DEMAND_SURGE_PROMO":        35,
    "FEEDBACK_LOOP":             20,
}
TASK_B_STRATA = {"DEMAND_SURGE_UNEXPLAINED", "DEMAND_SURGE_WEATHER",
                 "DEMAND_SURGE_PROMO", "FEEDBACK_LOOP"}

# --- D-010 held-out month ---------------------------------------------------
HOLDOUT_START = pd.Timestamp("2024-05-27")     # day 61 of 90
HOLDOUT_QUOTA = 40                             # 20% of each stratum

BASE_HOPS = {
    "CHRONIC_UNDERSTOCK": 1,
    "REPLENISHMENT_FAILURE": 2,
    "LATE_REPLENISHMENT": 2,
    "DEMAND_SURGE_UNEXPLAINED": 2,
    "DEMAND_SURGE_WEATHER": 3,
    "DEMAND_SURGE_PROMO": 3,
}

RAW_COLS = ["city_id", "store_id", "product_id", "dt", "sale_amount",
            "hours_sale", "hours_stock_status", "stock_hour6_22_cnt",
            "discount", "holiday_flag", "activity_flag",
            "precpt", "avg_temperature", "avg_humidity", "avg_wind_level"]


# ---------------------------------------------------------------------------
# Step 1 - feature extraction
# ---------------------------------------------------------------------------
def extract(batch) -> pd.DataFrame:
    df = batch.to_pandas()
    stock = np.stack(df.hours_stock_status.map(lambda x: np.asarray(x, np.int8)).values)
    sale = np.stack(df.hours_sale.map(lambda x: np.asarray(x, np.float32)).values)

    win = stock[:, OPEN_H:CLOSE_H]
    has_oos = win.any(axis=1)
    onset = np.where(has_oos, OPEN_H + win.argmax(axis=1), CLOSE_H)
    back = (stock[:, OPEN_H:CLOSE_H - 1] == 1) & (stock[:, OPEN_H + 1:CLOSE_H] == 0)

    # Integrity guard: the trading window must reproduce the dataset's own
    # stockout count exactly. A mismatch means the window constant is wrong.
    computed = (win == 1).sum(axis=1)
    if not np.array_equal(computed, df.stock_hour6_22_cnt.values):
        bad = int((computed != df.stock_hour6_22_cnt.values).sum())
        raise AssertionError(
            f"trading window [{OPEN_H}:{CLOSE_H}] disagrees with "
            f"stock_hour6_22_cnt on {bad}/{len(df)} rows")

    mask = (HOURS[None, :] >= OPEN_H) & (HOURS[None, :] < onset[:, None])
    pre_sales = (sale * mask).sum(axis=1)

    return pd.DataFrame({
        "store_id": df.store_id.values.astype(np.int32),
        "product_id": df.product_id.values.astype(np.int32),
        "city_id": df.city_id.values.astype(np.int16),
        "dt": pd.to_datetime(df.dt.values),
        "onset": onset.astype(np.int8),
        "oos_hours": df.stock_hour6_22_cnt.values.astype(np.int8),
        "has_oos": has_oos,
        "midday_restock": back.any(axis=1),
        "pre_sales": pre_sales.astype(np.float32),
        "pre_rate": (pre_sales / np.maximum(onset - OPEN_H, 1)).astype(np.float32),
        "full_sales": sale[:, OPEN_H:CLOSE_H].sum(axis=1).astype(np.float32),
        "discount": df.discount.values.astype(np.float32),
        "holiday_flag": df.holiday_flag.values.astype(np.int8),
        "activity_flag": df.activity_flag.values.astype(np.int8),
        "precpt": df.precpt.values.astype(np.float32),
        "avg_temperature": df.avg_temperature.values.astype(np.float32),
    })


def build_features() -> pd.DataFrame:
    t0 = time.time()
    pf = pq.ParquetFile(SRC)
    parts = [extract(b) for b in pf.iter_batches(batch_size=250_000, columns=RAW_COLS)]
    df = pd.concat(parts, ignore_index=True)
    print(f"  extracted {len(df):,} rows in {time.time()-t0:.1f}s")

    df = df.sort_values(["store_id", "product_id", "dt"]).reset_index(drop=True)
    g = df.groupby(["store_id", "product_id"], sort=False)

    # Entity-relative deviation. Raw covariates carry no signal (0.911/0.911/0.916).
    mu, sd = g.pre_rate.transform("mean"), g.pre_rate.transform("std").replace(0, np.nan)
    df["own_mean_rate"] = mu.astype(np.float32)
    df["rate_z"] = ((df.pre_rate - mu) / sd).fillna(0).astype(np.float32)

    p90 = g.oos_hours.transform(lambda s: s.quantile(0.90))
    df["own_p90_oos"] = p90.astype(np.float32)
    df["is_disruption"] = (df.oos_hours > p90) & (df.oos_hours >= 3)

    df["oos_freq_7d"] = g.has_oos.transform(
        lambda s: s.shift(1).rolling(7, min_periods=3).mean()).astype(np.float32)

    cg = df.groupby("city_id", sort=False)
    df["precpt_z"] = ((df.precpt - cg.precpt.transform("mean"))
                      / cg.precpt.transform("std")).fillna(0).astype(np.float32)

    # Feedback MUST be computed on the full daily series, never the filtered subset.
    consec = (df.dt - g.dt.shift(1)).dt.days == 1
    df["prev_oos_hours"] = g.oos_hours.shift(1)
    df["prev_rate_z"] = g.rate_z.shift(1)
    df["is_feedback"] = (consec & (df.prev_oos_hours >= 4) &
                         (df.prev_rate_z > 1.5) & (df.onset == OPEN_H) &
                         df.is_disruption).fillna(False)
    return df


# ---------------------------------------------------------------------------
# Step 2 - labelling with frozen thresholds
# ---------------------------------------------------------------------------
def label(df: pd.DataFrame, th: dict) -> pd.DataFrame:
    a = th["attribution"]
    surge = df.rate_z > a["surge_z"]
    promo = (df.discount < a["promo_discount_below"]) | \
            (df.activity_flag == a["promo_activity_flag"])
    wet = df.precpt_z > a["weather_z"]
    chronic = df.oos_freq_7d > a["chronic_freq_7d"]
    opens = df.onset == OPEN_H

    df["derived_label"] = np.select(
        [opens & ~df.midday_restock, opens & df.midday_restock,
         ~opens & surge & wet, ~opens & surge & promo, ~opens & surge,
         ~opens & ~surge & chronic],
        ["REPLENISHMENT_FAILURE", "LATE_REPLENISHMENT",
         "DEMAND_SURGE_WEATHER", "DEMAND_SURGE_PROMO",
         "DEMAND_SURGE_UNEXPLAINED", "CHRONIC_UNDERSTOCK"],
        default="AMBIGUOUS")

    df["hops"] = df.derived_label.map(BASE_HOPS).astype("float32")
    df.loc[surge & (df.oos_hours >= 4) & (df.derived_label != "AMBIGUOUS"), "hops"] += 1
    df.loc[df.is_feedback, "hops"] = 6
    df["task"] = np.where(df.hops >= 3, "AB", "A")

    # Feedback is its own sampling stratum so Task B stays viable.
    df["stratum"] = np.where(df.is_feedback, "FEEDBACK_LOOP", df.derived_label)
    df["case_id"] = ("S" + df.store_id.astype(str) + "_P" + df.product_id.astype(str)
                     + "_" + df.dt.dt.strftime("%Y%m%d"))
    return df


# ---------------------------------------------------------------------------
# Step 3 - stratified sampling
# ---------------------------------------------------------------------------
def sample(df: pd.DataFrame) -> pd.DataFrame:
    pool = df[df.is_disruption & (df.derived_label != "AMBIGUOUS")].copy()
    pool["in_holdout_month"] = pool.dt >= HOLDOUT_START

    total = sum(STRATA.values())
    picks = []
    for stratum, n in STRATA.items():
        s = pool[pool.stratum == stratum]
        n_hold = round(n * HOLDOUT_QUOTA / total)          # 20% of each stratum
        hold, main = s[s.in_holdout_month], s[~s.in_holdout_month]

        if len(hold) < n_hold or len(main) < n - n_hold:
            raise RuntimeError(f"{stratum}: insufficient pool "
                               f"(holdout {len(hold)}/{n_hold}, main {len(main)}/{n-n_hold})")

        picks.append(hold.sample(n_hold, random_state=SEED))
        picks.append(main.sample(n - n_hold, random_state=SEED))
        print(f"  {stratum:<26} {n:>3}  ({n_hold} holdout + {n-n_hold} main)"
              f"   pool={len(s):,}")

    gold = pd.concat(picks).sample(frac=1, random_state=SEED).reset_index(drop=True)
    gold.insert(0, "annotation_order", range(1, len(gold) + 1))
    return gold


# ---------------------------------------------------------------------------
# Step 4 - attach raw hourly arrays for the annotation dossiers
# ---------------------------------------------------------------------------
def attach_raw(gold: pd.DataFrame) -> pd.DataFrame:
    keys = set(zip(gold.store_id, gold.product_id, gold.dt.dt.strftime("%Y-%m-%d")))
    rows = []
    pf = pq.ParquetFile(SRC)
    for b in pf.iter_batches(batch_size=250_000, columns=RAW_COLS):
        d = b.to_pandas()
        m = [ (s, p, t) in keys for s, p, t in
              zip(d.store_id, d.product_id, d.dt) ]
        if any(m):
            rows.append(d[m])
    raw = pd.concat(rows, ignore_index=True)
    raw["dt"] = pd.to_datetime(raw.dt)
    raw = raw[["store_id", "product_id", "dt", "hours_sale", "hours_stock_status",
               "avg_humidity", "avg_wind_level"]]
    out = gold.merge(raw, on=["store_id", "product_id", "dt"], how="left")
    if out.hours_sale.isna().any():
        raise RuntimeError("raw arrays missing for some gold cases")
    return out


# ---------------------------------------------------------------------------
# Step 5 - verification
# ---------------------------------------------------------------------------
def verify(gold: pd.DataFrame) -> dict:
    checks = {
        "total == 200": len(gold) == 200,
        "case_id unique": gold.case_id.is_unique,
        "strata exact": gold.stratum.value_counts().to_dict() == STRATA,
        "holdout >= 40": int(gold.in_holdout_month.sum()) >= HOLDOUT_QUOTA,
        "no AMBIGUOUS": (gold.derived_label != "AMBIGUOUS").all(),
        "all disruption-grade": gold.is_disruption.all(),
        "task B >= 100": int((gold.task == "AB").sum()) >= 100,
        "no null arrays": gold.hours_sale.notna().all(),
        "feedback hops == 6": (gold.loc[gold.is_feedback, "hops"] == 6).all(),
    }
    checks = {k: bool(v) for k, v in checks.items()}   # numpy bool -> json-safe
    for k, v in checks.items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}")
    if not all(checks.values()):
        raise RuntimeError("verification failed")
    return checks


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    th = yaml.safe_load(CFG.read_text(encoding="utf-8"))

    print("\n[1/5] Extracting features from 4.5M rows...")
    df = build_features()

    print("\n[2/5] Labelling with frozen thresholds "
          f"(surge_z={th['attribution']['surge_z']}, "
          f"chronic={th['attribution']['chronic_freq_7d']})...")
    df = label(df, th)
    n_dis = int(df.is_disruption.sum())
    print(f"  disruption-grade: {n_dis:,} ({100*n_dis/len(df):.2f}%)")

    print("\n[3/5] Stratified sampling (seed=42)...")
    gold = sample(df)

    print("\n[4/5] Attaching raw hourly arrays...")
    gold = attach_raw(gold)

    print("\n[5/5] Verifying...")
    checks = verify(gold)

    pq_path = OUT_DIR / "gold_200.parquet"
    gold.to_parquet(pq_path, index=False)

    flat = gold.copy()
    flat["hours_sale"] = flat.hours_sale.map(lambda a: "|".join(f"{v:g}" for v in np.round(a, 2)))
    flat["hours_stock_status"] = flat.hours_stock_status.map(lambda a: "|".join(str(int(v)) for v in a))
    flat.to_excel(OUT_DIR / "gold_200.xlsx", index=False)

    digest = hashlib.sha256(pq_path.read_bytes()).hexdigest()[:16]
    manifest = {
        "created": pd.Timestamp.utcnow().isoformat(),
        "seed": SEED, "n": len(gold), "sha256_16": digest,
        "thresholds_version": th.get("version"),
        "strata": STRATA,
        "holdout_start": str(HOLDOUT_START.date()),
        "holdout_n": int(gold.in_holdout_month.sum()),
        "task_a_n": len(gold), "task_b_n": int((gold.task == "AB").sum()),
        "checks": checks,
    }
    (OUT_DIR / "gold_200_manifest.json").write_text(json.dumps(manifest, indent=2))

    print(f"\nWritten: {pq_path}")
    print(f"         {OUT_DIR/'gold_200.xlsx'}")
    print(f"         {OUT_DIR/'gold_200_manifest.json'}")
    print(f"\nSHA256[:16] = {digest}   <- record this; the set is now frozen")
    print(f"Task A = {len(gold)}   Task B = {int((gold.task=='AB').sum())}   "
          f"holdout = {int(gold.in_holdout_month.sum())}")


if __name__ == "__main__":
    main()
