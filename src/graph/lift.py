"""Conditional-lift attribution: the statistical component without generation.

This is the estimator EXP-03 uses. It is the same conditional-lift machinery
that weights edges in the causal graph, applied directly to root-cause
attribution rather than to path construction.

    lift(c | f=v) = P(c | f=v) / P(c)

Feature evidence is combined under a conditional-independence assumption:

    score(c) = P(c) * prod_f lift(c | f=v_f)

The independence assumption is not defensible in general -- onset hour and
pre-onset selling rate are plainly related -- and it is stated rather than
concealed. EXP-03 exists to establish what statistical association alone
achieves, not to be a strong classifier.


TWO BINNING MODES
-----------------

`quantile` (EXP-03, the baseline)
    Continuous features are cut at quantiles learned from the training pool.
    The estimator is given the same information EXP-01 receives -- the raw
    record plus the store-product's own typical figures -- and must discover
    its own decision boundaries. It cannot reconstruct `rate_z`, because the
    per-series standard deviation is not supplied to any condition.

`rule` (EXP-03D, a diagnostic, NOT a baseline)
    Features are cut at the labelling rule's own thresholds. This recovers the
    labelling function exactly and scores 100%, which is a tautology rather
    than a result. It is retained because "the derived labels are a
    deterministic function of six quantities" is a genuine and reportable
    property of the benchmark, and stating it explicitly is what allows the
    other conditions to be read correctly.

Absolute covariates were measured not to discriminate between causes (discount
means 0.911 / 0.911 / 0.916 across supply failures, demand-driven stockouts and
clean days), so a model built on them alone would fail regardless of estimator.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CLASSES = [
    "REPLENISHMENT_FAILURE", "LATE_REPLENISHMENT",
    "DEMAND_SURGE_WEATHER", "DEMAND_SURGE_PROMO",
    "DEMAND_SURGE_UNEXPLAINED", "CHRONIC_UNDERSTOCK",
]

# First node of each class's canonical chain -- what a single-hop attribution
# names as the cause.
ROOT_NODE = {
    "REPLENISHMENT_FAILURE":    "ReplenishmentFailure",
    "LATE_REPLENISHMENT":       "LateReplenishment",
    "DEMAND_SURGE_WEATHER":     "PrecipitationAnomaly",
    "DEMAND_SURGE_PROMO":       "PromoEvent",
    "DEMAND_SURGE_UNEXPLAINED": "DemandRateSurge",
    "CHRONIC_UNDERSTOCK":       "ChronicUnderstock",
}

EPS = 1e-6

# Continuous features available to the baseline. Each is quantile-binned from
# the training pool. `rate_ratio` is the closest a condition can get to a
# deviation measure using only what appears in the record: the pre-onset
# selling rate against the series' own typical rate. The standard deviation
# needed for a true z-score is supplied to no condition.
CONTINUOUS = ["onset", "oos_hours", "pre_rate", "rate_ratio",
              "precpt", "oos_freq_7d"]


def _derived(row) -> dict[str, float]:
    own = float(getattr(row, "own_mean_rate", np.nan))
    pre = float(row.pre_rate)
    return {
        "onset": float(row.onset),
        "oos_hours": float(row.oos_hours),
        "pre_rate": pre,
        "rate_ratio": pre / max(own, EPS) if own == own else np.nan,
        "precpt": float(row.precpt),
        "oos_freq_7d": float(getattr(row, "oos_freq_7d", np.nan)),
    }


def _categorical(row) -> dict[str, str]:
    return {
        "restock": "yes" if bool(row.midday_restock) else "no",
        "promo": "yes" if (float(row.discount) < 1.0
                           or int(row.activity_flag) == 1) else "no",
        "dow": str(pd.Timestamp(row.dt).dayofweek),
    }


# ------------------------------------------------------------ rule binning
def _rule_bins(row) -> dict[str, str]:
    """The labelling rule's own thresholds. Diagnostic use only."""
    def z(v, lo=0.0, mid=1.0, hi=2.0):
        if v != v:
            return "unknown"
        return ("below" if v < lo else "normal" if v < mid
                else "elevated" if v < hi else "high")

    return {
        "onset": "opening" if int(row.onset) <= 6 else
                 "morning" if int(row.onset) <= 11 else
                 "midday" if int(row.onset) <= 15 else "evening",
        "rate_z": z(float(getattr(row, "rate_z", np.nan))),
        "weather": z(float(getattr(row, "precpt_z", np.nan))),
        "chronic": ("unknown" if getattr(row, "oos_freq_7d", np.nan) !=
                    getattr(row, "oos_freq_7d", np.nan)
                    else "frequent" if float(row.oos_freq_7d) > 0.3
                    else "infrequent"),
        **{k: v for k, v in _categorical(row).items() if k != "dow"},
    }


class LiftModel:
    """Conditional-lift attribution fitted on training data only."""

    def __init__(self, mode: str = "quantile", bins: int = 4, alpha: float = 1.0):
        if mode not in {"quantile", "rule"}:
            raise ValueError("mode must be 'quantile' or 'rule'")
        self.mode = mode
        self.bins = bins
        self.alpha = alpha
        self.prior: dict[str, float] = {}
        self.lift: dict[str, dict[str, dict[str, float]]] = {}
        self.edges: dict[str, np.ndarray] = {}
        self.n = 0

    # -------------------------------------------------------------- binning
    def _fit_edges(self, pool: pd.DataFrame) -> None:
        """Learn quantile cut points from training data only."""
        vals = pd.DataFrame([_derived(r) for r in pool.itertuples()])
        qs = np.linspace(0, 1, self.bins + 1)[1:-1]
        for col in CONTINUOUS:
            v = vals[col].dropna()
            self.edges[col] = np.unique(np.quantile(v, qs)) if len(v) else np.array([])

    def _bin(self, row) -> dict[str, str]:
        if self.mode == "rule":
            return _rule_bins(row)
        d = _derived(row)
        out = {}
        for col in CONTINUOUS:
            v = d[col]
            if v != v:
                out[col] = "unknown"
            else:
                out[col] = f"q{int(np.searchsorted(self.edges[col], v))}"
        out.update(_categorical(row))
        return out

    # ---------------------------------------------------------------- fit
    def fit(self, pool: pd.DataFrame) -> "LiftModel":
        """Estimate priors and per-feature lifts. `pool` must exclude the
        evaluation set; the caller is responsible for that separation."""
        self.n = len(pool)
        if self.mode == "quantile":
            self._fit_edges(pool)

        counts = pool.derived_label.value_counts()
        self.prior = {c: float(counts.get(c, 0) + self.alpha)
                      / (self.n + self.alpha * len(CLASSES)) for c in CLASSES}

        feats = pd.DataFrame([self._bin(r) for r in pool.itertuples()])
        feats["label"] = pool.derived_label.to_numpy()

        for col in [c for c in feats.columns if c != "label"]:
            self.lift[col] = {}
            for value, grp in feats.groupby(col):
                sub = grp["label"].value_counts()
                tot = len(grp)
                self.lift[col][value] = {
                    c: ((sub.get(c, 0) + self.alpha) /
                        (tot + self.alpha * len(CLASSES))) / self.prior[c]
                    for c in CLASSES
                }
        return self

    # ------------------------------------------------------------- predict
    def score(self, row) -> dict[str, float]:
        """Posterior-proportional score per class, normalised to sum to 1."""
        f = self._bin(row)
        raw = {}
        for c in CLASSES:
            s = np.log(self.prior[c])
            for col, value in f.items():
                table = self.lift.get(col, {}).get(value)
                if table:
                    s += np.log(max(table[c], 1e-9))
            raw[c] = s
        mx = max(raw.values())
        exp = {c: float(np.exp(v - mx)) for c, v in raw.items()}
        total = sum(exp.values())
        return {c: v / total for c, v in exp.items()}

    def predict(self, row) -> tuple[str, list[str], float, dict[str, float]]:
        s = self.score(row)
        ranked = sorted(s, key=s.get, reverse=True)
        return ranked[0], ranked, s[ranked[0]], s

    # ----------------------------------------------------------- reporting
    def determinism(self, pool: pd.DataFrame) -> dict:
        """How far the feature set alone determines the label.

        A value of 1.0 means every distinct feature profile maps to exactly
        one label, i.e. the estimator is recovering a deterministic function
        rather than learning an association.
        """
        feats = pd.DataFrame([self._bin(r) for r in pool.itertuples()])
        feats["label"] = pool.derived_label.to_numpy()
        cols = [c for c in feats.columns if c != "label"]
        g = feats.groupby(cols)["label"]
        nunique = g.nunique()
        sizes = g.size()
        ambiguous_cases = int(sizes[nunique > 1].sum())
        return {
            "profiles": int(len(nunique)),
            "deterministic_profiles": int((nunique == 1).sum()),
            "share_deterministic": float((nunique == 1).mean()),
            "cases_on_ambiguous_profile": ambiguous_cases,
            "share_cases_ambiguous": float(ambiguous_cases / len(feats)),
        }

    def top_associations(self, k: int = 3) -> pd.DataFrame:
        """Strongest feature-value to class associations, for the write-up."""
        rows = [{"feature": col, "value": value, "class": c, "lift": lv}
                for col, values in self.lift.items()
                for value, table in values.items()
                for c, lv in table.items()]
        df = pd.DataFrame(rows).sort_values("lift", ascending=False)
        return df.groupby("feature").head(k).sort_values(
            ["feature", "lift"], ascending=[True, False])
