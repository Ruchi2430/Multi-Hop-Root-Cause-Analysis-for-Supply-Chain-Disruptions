"""Leakage guards must raise. These protect frozen decision D-005."""
import pandas as pd
import pytest

from src.core.assertions import LeakageError, assert_fit_mask_valid


def _df(n=10):
    return pd.DataFrame({"case_id": range(n), "dt": pd.date_range("2024-01-01", periods=n)})


def test_missing_mask_raises():
    with pytest.raises(LeakageError, match="required"):
        assert_fit_mask_valid(_df(), None)


def test_all_true_mask_raises_outside_spatial():
    df = _df()
    with pytest.raises(LeakageError, match="ALL rows"):
        assert_fit_mask_valid(df, pd.Series([True] * len(df)), mode="main")


def test_all_true_mask_allowed_in_spatial():
    df = _df()
    assert_fit_mask_valid(df, pd.Series([True] * len(df)), mode="spatial")


def test_length_mismatch_raises():
    with pytest.raises(LeakageError, match="length"):
        assert_fit_mask_valid(_df(10), pd.Series([True] * 5))
