"""Entity-relative deviation features.

Raw covariates carry no discriminative signal (measured: discount means
0.911 / 0.911 / 0.916 across supply failures, demand-driven stockouts and
clean days). Everything must be deviation from an entity's own history.
"""
import numpy as np
import pandas as pd

from src.core.assertions import assert_fit_mask_valid


def add_entity_baseline(df: pd.DataFrame, entity_cols: list[str], value_col: str,
                        fit_mask: pd.Series, *, mode: str = "main",
                        use_dow: bool = True, min_obs: int = 10) -> pd.DataFrame:
    """Z-score `value_col` against that entity's OWN distribution.

    Statistics are fitted ONLY where fit_mask is True. No default - see D-005.
    """
    assert_fit_mask_valid(df, fit_mask, mode)
    raise NotImplementedError("TODO: implement per CODING_GUIDE.md section 8")


def fit_mask_for(df: pd.DataFrame, mode: str, test_ids=None, train_end=None,
                 holdout_cities=None) -> pd.Series:
    """Build the fit mask for one of the three leakage modes [D-005]."""
    raise NotImplementedError("TODO: implement per CODING_GUIDE.md section 8")
