"""The gold set is frozen. These tests fail if it changes."""
import hashlib
from pathlib import Path

import pandas as pd
import pytest

GOLD = Path("data/processed/gold_200.parquet")
EXPECTED_SHA16 = "bfeb38a57954b3db"

STRATA = {"CHRONIC_UNDERSTOCK": 25, "REPLENISHMENT_FAILURE": 25,
          "LATE_REPLENISHMENT": 25, "DEMAND_SURGE_UNEXPLAINED": 35,
          "DEMAND_SURGE_WEATHER": 35, "DEMAND_SURGE_PROMO": 35,
          "FEEDBACK_LOOP": 20}


@pytest.fixture(scope="module")
def gold():
    if not GOLD.exists():
        pytest.skip("gold set not built")
    return pd.read_parquet(GOLD)


def test_hash_unchanged():
    if not GOLD.exists():
        pytest.skip("gold set not built")
    got = hashlib.sha256(GOLD.read_bytes()).hexdigest()[:16]
    assert got == EXPECTED_SHA16, f"gold set changed: {got}"


def test_size(gold):
    assert len(gold) == 200


def test_strata_exact(gold):
    assert gold.stratum.value_counts().to_dict() == STRATA


def test_task_b_corpus(gold):
    assert (gold.task == "AB").sum() == 125


def test_holdout_quota(gold):
    assert gold.in_holdout_month.sum() >= 40


def test_no_ambiguous(gold):
    assert (gold.derived_label != "AMBIGUOUS").all()


def test_case_ids_unique(gold):
    assert gold.case_id.is_unique


def test_floors(gold):
    """Floors are computed from LABELS, not sampling strata.

    FEEDBACK_LOOP is a stratum whose cases carry underlying labels
    REPLENISHMENT_FAILURE and LATE_REPLENISHMENT. Computing the floor from
    strata understates it. See D-013.
    """
    a = gold.derived_label.value_counts()
    b = gold[gold.task == "AB"].derived_label.value_counts()
    assert round(100 * a.max() / len(gold), 2) == 21.50
    assert round(100 * b.max() / (gold.task == "AB").sum(), 2) == 28.00
