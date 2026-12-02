"""Event-node activation from raw evidence.

Turns one case into the set of typed event nodes it supports. This is the
step that decides what the graph is allowed to see, and it is where the
circularity exposed by EXP-04 has to be prevented.

TWO KINDS OF ACTIVATION
-----------------------

*Observable* conditions are read directly off the record and involve no
threshold at all: the store either opened without stock or it did not; a
promotion either ran or it did not. These carry no risk of encoding the
labelling rule, because they are facts rather than tests.

*Statistical* conditions require a boundary -- was selling unusually fast,
was rainfall unusually high. These are cut at **quantiles learned from the
training pool**, never at the labelling rule's own thresholds. EXP-04
established that using the rule's thresholds recovers the labelling function
exactly and makes Task A a tautology. The graph must not inherit that.

The information available here is therefore the same as EXP-03 receives:
the raw record plus the store-product's own typical figures. The per-series
standard deviation, which the rule uses, is supplied to no condition.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

OPEN_H = 6
EPS = 1e-6

# Node type -> root-cause label, for nodes that can terminate a chain.
ROOT_TO_LABEL = {
    "ReplenishmentFailure":  "REPLENISHMENT_FAILURE",
    "LateReplenishment":     "LATE_REPLENISHMENT",
    "PrecipitationAnomaly":  "DEMAND_SURGE_WEATHER",
    "PromoEvent":            "DEMAND_SURGE_PROMO",
    "HolidayEvent":          "DEMAND_SURGE_PROMO",
    "DemandRateSurge":       "DEMAND_SURGE_UNEXPLAINED",
    "ChronicUnderstock":     "CHRONIC_UNDERSTOCK",
    "UnderstatedForecast":   "REPLENISHMENT_FAILURE",
}

# Quantile used as the activation boundary for each statistical condition.
# Learned from the training pool; deliberately not the rule's thresholds.
STAT_QUANTILES = {
    "rate_ratio":   0.70,    # DemandRateSurge
    "precpt":       0.80,    # PrecipitationAnomaly
    "oos_freq_7d":  0.60,    # ChronicUnderstock
    "oos_hours":    0.50,    # CensoredDemand severity
    "prev_oos":     0.50,    # UnderstatedForecast
    "onset_early":  0.40,    # EarlyDepletion
}

# The symptom floor is NOT learned. It is the pre-registered value from
# config/thresholds.yaml (symptom.disruption_floor_hours), the same floor the
# benchmark uses to define a disruption at all. Learning it from a corpus
# containing controls put the boundary at 12 hours, above which only 39 of 100
# evaluation cases activated the terminal node and 65 retrieved no path.
# It is a symptom definition, not a cause-discriminating threshold, so taking
# it from the declared configuration is legitimate.
EXTENDED_FLOOR_HOURS = 3


def _ratio(row) -> float:
    own = float(getattr(row, "own_mean_rate", np.nan))
    if own != own:
        return np.nan
    return float(row.pre_rate) / max(own, EPS)


class NodeActivator:
    """Learns activation boundaries from training data, then applies them."""

    def __init__(self, quantiles: dict[str, float] | None = None):
        self.q = dict(STAT_QUANTILES if quantiles is None else quantiles)
        self.cut: dict[str, float] = {}

    def fit(self, pool: pd.DataFrame) -> "NodeActivator":
        ratio = np.array([_ratio(r) for r in pool.itertuples()], dtype=float)
        prev = pool.get("prev_oos_hours", pd.Series(np.nan, index=pool.index))

        def q(values, key):
            v = pd.Series(values).dropna()
            return float(np.quantile(v, self.q[key])) if len(v) else np.inf

        self.cut = {
            "rate_ratio":  q(ratio, "rate_ratio"),
            "precpt":      q(pool.precpt, "precpt"),
            "oos_freq_7d": q(pool.oos_freq_7d, "oos_freq_7d"),
            "oos_hours":   q(pool.oos_hours, "oos_hours"),
            "prev_oos":    q(prev, "prev_oos"),
            "onset_early": q(pool.onset, "onset_early"),
            "extended":    float(EXTENDED_FLOOR_HOURS),
        }
        return self

    # ------------------------------------------------------------ activate
    def activate(self, row) -> dict[str, dict]:
        """Return {node_type: evidence} for every node this case supports."""
        c = self.cut
        onset = int(row.onset)
        opens_empty = onset == OPEN_H                     # observable fact
        restock = bool(row.midday_restock)                # observable fact
        ratio = _ratio(row)
        freq = float(getattr(row, "oos_freq_7d", np.nan))
        prev = float(getattr(row, "prev_oos_hours", np.nan))

        surge = ratio == ratio and ratio > c["rate_ratio"]
        wet = float(row.precpt) > c["precpt"]
        chronic = freq == freq and freq > c["oos_freq_7d"]
        severe = int(row.oos_hours) > c["oos_hours"]
        early = (not opens_empty) and onset <= c["onset_early"]
        promo = float(row.discount) < 1.0 or int(row.activity_flag) == 1
        holiday = int(getattr(row, "holiday_flag", 0)) == 1
        prev_out = prev == prev and prev > c["prev_oos"]

        n: dict[str, dict] = {}

        # --- terminal: the symptom, itself a learned condition ---
        # Hard-coding this as always-active would make every edge into it
        # carry lift exactly 1 and be discarded. Control cases must be able
        # to lack the symptom for the edges into it to be estimable at all.
        if int(row.oos_hours) >= c["extended"]:
            n["ExtendedStockout"] = {"hours": int(row.oos_hours),
                                     "floor": c["extended"],
                                     "basis": "pre-registered symptom floor"}

        # --- observable, no threshold involved ---
        if opens_empty:
            n["OpenStockout"] = {"onset": onset, "basis": "observed"}
            if restock:
                n["LateReplenishment"] = {"basis": "observed: stock returned same day"}
            else:
                n["ReplenishmentFailure"] = {"basis": "observed: stock never returned"}
        if promo:
            n["PromoEvent"] = {"discount": float(row.discount),
                               "activity": int(row.activity_flag),
                               "basis": "observed"}
        if holiday:
            n["HolidayEvent"] = {"basis": "observed"}

        # --- statistical, boundaries learned from training data ---
        if surge:
            n["DemandRateSurge"] = {"rate_ratio": round(ratio, 3),
                                    "cut": round(c["rate_ratio"], 3),
                                    "basis": "learned quantile"}
        if wet:
            n["PrecipitationAnomaly"] = {"precpt": float(row.precpt),
                                         "cut": round(c["precpt"], 3),
                                         "basis": "learned quantile"}
        if chronic:
            n["ChronicUnderstock"] = {"freq_7d": round(freq, 3),
                                      "cut": round(c["oos_freq_7d"], 3),
                                      "basis": "learned quantile"}
        if early:
            n["EarlyDepletion"] = {"onset": onset,
                                   "cut": round(c["onset_early"], 1),
                                   "basis": "learned quantile"}
        if surge and severe:
            n["CensoredDemand"] = {"hours": int(row.oos_hours),
                                   "basis": "surge plus extended stockout"}
        if prev_out and opens_empty:
            n["UnderstatedForecast"] = {"prev_oos_hours": prev,
                                        "basis": "prior day ran out"}
        return n

    def activate_frame(self, pool: pd.DataFrame) -> pd.DataFrame:
        """Boolean activation matrix over the pool, used to weight edges."""
        rows = [{k: True for k in self.activate(r)} for r in pool.itertuples()]
        return pd.DataFrame(rows).fillna(False).astype(bool)
