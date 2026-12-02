"""Blind annotation must be provably blind."""
import pytest

from src.annotation.dossier import FORBIDDEN, assert_no_leakage


def test_clean_dossier_passes():
    assert_no_leakage({"case_id": "S1_P1_20240401", "hourly_sales": [0.0] * 24})


@pytest.mark.parametrize("field", sorted(FORBIDDEN))
def test_each_forbidden_field_raises(field):
    with pytest.raises(AssertionError, match="leaks"):
        assert_no_leakage({"case_id": "x", field: "anything"})
