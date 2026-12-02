"""Prompt templates. Versioned - a change here means a new experiment ID."""
from __future__ import annotations

PROMPT_VERSION = "v1.0"

VOCAB_BLOCK = """PERMITTED NODE TYPES
  Triggers      PrecipitationAnomaly, PromoEvent, HolidayEvent,
                ChronicUnderstock, ReplenishmentFailure, LateReplenishment,
                UnderstatedForecast
  Intermediate  DemandRateSurge, EarlyDepletion, CensoredDemand, OpenStockout
  Terminal      ExtendedStockout

ROOT CAUSE LABELS
  REPLENISHMENT_FAILURE      opened with no stock and never restocked that day
  LATE_REPLENISHMENT         opened with no stock but was restocked later
  DEMAND_SURGE_WEATHER       sold unusually fast, rainfall was unusually high
  DEMAND_SURGE_PROMO         sold unusually fast, a promotion was running
  DEMAND_SURGE_UNEXPLAINED   sold unusually fast, no external driver identified
  CHRONIC_UNDERSTOCK         did not sell unusually fast, runs out most days"""

OUTPUT_BLOCK = """Return JSON only, no other text:

{
  "verdict": "diagnosis" or "insufficient_evidence",
  "root_cause": "<one label from the list>",
  "ranked_causes": ["<most likely>", "<second>", "<third>"],
  "chain": ["<node type>", "<node type>", ...],
  "narrative": "<two or three sentences a store manager would understand>",
  "confidence": <number between 0 and 1>
}

The chain runs from trigger to symptom and must end at ExtendedStockout.
Use only node types from the permitted list. Do not invent new ones."""

SYSTEM = """You are a retail supply chain analyst diagnosing why a store ran out of stock.

A store running out is not automatically a failure - in fresh grocery, selling
out is routine. You are shown cases that were unusual for that specific store
and product.

Two principles matter more than anything else:

1. TIMING REVEALS CAUSE. A store already empty when it opens did not sell out,
   because no trading had happened. Something upstream failed. A store that had
   stock at opening and emptied during the day was consumed by demand.

2. JUDGE AGAINST THAT STORE'S OWN NORMAL, NOT ABSOLUTE NUMBERS. Twelve units
   sold is fast for a store that usually sells three and slow for one that
   usually sells forty. Always compare to the typical figures supplied.

If the evidence does not support any single cause, say so rather than guessing."""


def exp01_user(evidence: str) -> str:
    """EXP-01 - unstructured. Raw records only, no retrieval, no graph."""
    return f"""Diagnose the root cause of this stockout.

{evidence}

{VOCAB_BLOCK}

{OUTPUT_BLOCK}"""


def exp02_user(evidence: str, neighbours: str) -> str:
    """EXP-02 - similarity retrieval. Past cases with known causes."""
    return f"""Diagnose the root cause of this stockout.

{evidence}

SIMILAR PAST CASES WITH KNOWN CAUSES
{neighbours}

These past cases are retrieved by surface similarity. They may or may not share
the same underlying cause as the case you are diagnosing. Weigh them against
the record itself.

{VOCAB_BLOCK}

{OUTPUT_BLOCK}"""


# ---------------------------------------------------------------- EXP-06
SYSTEM_GRAPH = """You are a retail supply chain analyst diagnosing why a store ran out of stock.

You are given candidate causal paths retrieved from a validated causal graph,
together with the raw record and the conditions that hold in this specific case.

Your task is to choose among the candidates, not to invent one.

Two principles govern the choice:

1. EDGE WEIGHTS ARE POPULATION AVERAGES, NOT CASE EVIDENCE. A lift of 1.15
   means that cause raises the odds of the effect by 15% across thousands of
   cases. It says nothing about how strongly the condition holds here. A
   promotion of 5% off and rainfall at three times its threshold may carry
   similar edge weights while being very different evidence in this case.
   Prefer the path whose conditions are most strongly supported by THIS
   record, and say so when you override the higher-scoring path.

2. TIMING STILL REVEALS CAUSE. A store already empty when it opens did not
   sell out, because no trading had happened. A store that had stock at
   opening and emptied during the day was consumed by demand.

You may only cite edge identifiers that appear in the supplied edge table. If
no candidate path is adequately supported, return insufficient_evidence rather
than selecting the least bad option."""


def exp06_user(evidence: str, conditions: str, paths: str,
               edges: str) -> str:
    """EXP-06 - graph retrieval plus constrained generative selection."""
    return f"""Diagnose the root cause of this stockout by selecting among the
retrieved candidate paths.

{evidence}

CONDITIONS ACTIVE IN THIS CASE
{conditions}

CANDIDATE CAUSAL PATHS (retrieved from the graph, ranked by combined edge weight)
{paths}

EDGE TABLE - you may cite only these identifiers
{edges}

{VOCAB_BLOCK}

Return JSON only, no other text:

{{
  "verdict": "diagnosis" or "insufficient_evidence",
  "chosen_path": <the number of the path you select, or null>,
  "root_cause": "<one label from the list>",
  "ranked_causes": ["<most likely>", "<second>", "<third>"],
  "chain": ["<node type>", "<node type>", ...],
  "evidence_refs": ["<edge id>", "<edge id>", ...],
  "overrode_top_path": true or false,
  "narrative": "<two or three sentences a store manager would understand>",
  "confidence": <number between 0 and 1>
}}

The chain must match the path you selected. Every edge id in evidence_refs must
appear in the edge table above. Set overrode_top_path to true if you did not
select path [1], and explain why in the narrative."""
