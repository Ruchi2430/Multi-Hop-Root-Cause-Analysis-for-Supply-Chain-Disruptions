"""Offline verification of the EXP-01 and EXP-02 pipelines.

These run the full generative path against a stubbed model, so the parsing,
vocabulary checking, fabrication detection and result schema can all be
verified without spending a single API call.
"""
import json
from pathlib import Path

import pandas as pd
import pytest

from src.evaluation.metrics import CLASSES, evaluate
from src.reasoning import prompts, render
from src.reasoning.client import LLMResult, _extract_json
from src.runner import pipelines

GOLD = Path("data/processed/gold_200.parquet")


@pytest.fixture(scope="module")
def case():
    if not GOLD.exists():
        pytest.skip("gold set not built")
    return next(pd.read_parquet(GOLD).head(1).itertuples())


class StubLLM:
    """Returns a fixed response. Records what it was asked."""

    def __init__(self, payload, ok=True):
        self.payload, self.ok, self.calls = payload, ok, []

    def complete(self, system, user, seed=None):
        # Mirrors LLMClient.complete, which forwards the seed to the provider.
        # Without the parameter the stub diverges from the interface it stands
        # in for and every pipeline test fails on a TypeError.
        self.calls.append((system, user, seed))
        if not self.ok:
            return LLMResult(ok=False, error="stubbed failure", latency_s=0.1)
        return LLMResult(ok=True, data=self.payload, raw=json.dumps(self.payload),
                         prompt_tokens=1200, completion_tokens=180, latency_s=0.4)


GOOD = {
    "verdict": "diagnosis",
    "root_cause": "DEMAND_SURGE_WEATHER",
    "ranked_causes": ["DEMAND_SURGE_WEATHER", "DEMAND_SURGE_PROMO",
                      "DEMAND_SURGE_UNEXPLAINED"],
    "chain": ["PrecipitationAnomaly", "DemandRateSurge", "EarlyDepletion",
              "ExtendedStockout"],
    "narrative": "Heavy rain drove unusually fast selling and the shelf emptied early.",
    "confidence": 0.78,
}


# ------------------------------------------------------------ JSON parsing
def test_parses_bare_json():
    assert _extract_json('{"a": 1}')["a"] == 1


def test_parses_fenced_json():
    assert _extract_json('```json\n{"a": 1}\n```')["a"] == 1


def test_parses_json_with_surrounding_prose():
    assert _extract_json('Here is my answer:\n{"a": 1}\nHope that helps.')["a"] == 1


def test_rejects_non_json():
    with pytest.raises(ValueError):
        _extract_json("no object here")


# ------------------------------------------------------------ rendering
def test_raw_evidence_excludes_derived_fields(case):
    text = render.raw_evidence(case)
    for leaked in ["derived_label", "rate_z", "stratum", "is_feedback",
                   case.derived_label]:
        assert leaked not in text, f"evidence leaks {leaked}"


def test_raw_evidence_covers_trading_hours_only(case):
    text = render.raw_evidence(case)
    assert "06:00 to 21:00" in text
    assert "\n    22 |" not in text        # hour 22 is post-closing


def test_prompt_declares_vocabulary():
    u = prompts.exp01_user("EVIDENCE")
    for label in CLASSES:
        assert label in u


# ------------------------------------------------------------ EXP-01
def test_exp01_produces_valid_row(case):
    ctx = {"llm": StubLLM(GOOD)}
    r = pipelines.exp01_flat_llm(case, {"abstention": True}, 42, ctx)
    assert r["pred_label"] == "DEMAND_SURGE_WEATHER"
    assert r["pred_chain"][-1] == "ExtendedStockout"
    assert r["total_tokens"] == 1380
    assert r["error"] is None
    assert r["true_label"] == case.derived_label


def test_exp01_flags_label_outside_vocabulary(case):
    bad = {**GOOD, "root_cause": "SOMETHING_INVENTED"}
    r = pipelines.exp01_flat_llm(case, {}, 42, {"llm": StubLLM(bad)})
    assert "outside vocabulary" in r["error"]


def test_exp01_records_model_failure(case):
    r = pipelines.exp01_flat_llm(case, {}, 42, {"llm": StubLLM(GOOD, ok=False)})
    assert r["pred_label"] is None
    assert "stubbed failure" in r["error"]


def test_abstention_can_be_disabled(case):
    abst = {**GOOD, "verdict": "insufficient_evidence"}
    on = pipelines.exp01_flat_llm(case, {"abstention": True}, 42, {"llm": StubLLM(abst)})
    off = pipelines.exp01_flat_llm(case, {"abstention": False}, 42, {"llm": StubLLM(abst)})
    assert on["pred_verdict"] == "insufficient_evidence"
    assert off["pred_verdict"] == "diagnosis"


# ------------------------------------------------------------ EXP-02
def test_exp02_retrieves_and_flags_near_tie(case):
    pool = pd.DataFrame({
        "derived_label": ["DEMAND_SURGE_WEATHER", "CHRONIC_UNDERSTOCK"],
        "stratum": ["DEMAND_SURGE_WEATHER", "CHRONIC_UNDERSTOCK"],
    })

    class StubEmb:
        def encode(self, texts, **kw):
            import numpy as np
            return np.array([[1.0, 0.0]], dtype="float32")

    import numpy as np
    ctx = {"llm": StubLLM(GOOD), "top_k": 2,
           "index": (StubEmb(), pool, ["sig a", "sig b"],
                     np.array([[0.90, 0.1], [0.88, 0.1]], dtype="float32"))}
    r = pipelines.exp02_vector_rag(case, {"near_tie_gap": 0.10}, 42, ctx)
    assert r["n_candidate_paths"] == 2
    assert r["near_tie"] is True          # 0.90 vs 0.88 is within 0.10
    assert "recorded cause" in ctx["llm"].calls[0][1]


# ------------------------------------------------------------ fabrication
def test_invented_node_is_counted():
    df = pd.DataFrame([{
        "true_label": "DEMAND_SURGE_WEATHER", "pred_label": "DEMAND_SURGE_WEATHER",
        "pred_ranked": ["DEMAND_SURGE_WEATHER"], "true_hops": 4, "task": "AB",
        "gold_chain": ["PrecipitationAnomaly", "DemandRateSurge",
                       "EarlyDepletion", "ExtendedStockout"],
        "pred_chain": ["PrecipitationAnomaly", "MadeUpNode", "ExtendedStockout"],
        "pred_verdict": "diagnosis", "pred_confidence": 0.8,
        "latency_s": 0.4, "total_tokens": 1380, "error": None,
    }])
    res = evaluate(df)
    assert res["faithfulness"]["n_invented_nodes"] == 1
    assert res["faithfulness"]["grounding_rate"] == pytest.approx(2 / 3)


def test_clean_chain_is_fully_grounded():
    df = pd.DataFrame([{
        "true_label": "DEMAND_SURGE_WEATHER", "pred_label": "DEMAND_SURGE_WEATHER",
        "pred_ranked": ["DEMAND_SURGE_WEATHER"], "true_hops": 4, "task": "AB",
        "gold_chain": GOOD["chain"], "pred_chain": GOOD["chain"],
        "pred_verdict": "diagnosis", "pred_confidence": 0.8,
        "latency_s": 0.4, "total_tokens": 1380, "error": None,
    }])
    res = evaluate(df)
    assert res["faithfulness"]["grounding_rate"] == 1.0
    assert res["task_b"]["exact_match"] == 1.0
    assert res["task_b"]["directional_accuracy"] == 1.0
