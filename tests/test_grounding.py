"""Fabrication detection."""
from src.reasoning.grounding import grounding_rate, hallucinated_edges


class FakeGraph:
    edge_ids = {"e_1", "e_2", "e_3"}


def test_all_real_edges():
    out = {"verdict": "diagnosis", "evidence_refs": ["e_1", "e_2"]}
    assert grounding_rate(out, FakeGraph()) == 1.0


def test_one_fabricated_edge():
    out = {"verdict": "diagnosis", "evidence_refs": ["e_1", "e_999"]}
    assert grounding_rate(out, FakeGraph()) == 0.5
    assert hallucinated_edges(out, FakeGraph()) == ["e_999"]


def test_abstention_with_no_refs_is_grounded():
    out = {"verdict": "insufficient_evidence", "evidence_refs": []}
    assert grounding_rate(out, FakeGraph()) == 1.0


def test_diagnosis_with_no_refs_is_ungrounded():
    out = {"verdict": "diagnosis", "evidence_refs": []}
    assert grounding_rate(out, FakeGraph()) == 0.0
