"""Canonical data contracts. No module after ingest touches raw columns."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class Event:
    event_id: str
    layer: str
    event_type: str
    entity_id: str
    timestamp: datetime | None
    magnitude: float
    z_score: float
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CausalEdge:
    edge_id: str
    source_id: str
    target_id: str
    edge_type: str
    weight: float
    ci_low: float
    ci_high: float
    p_adj: float
    n_support: int
    provenance: str = "observed"
    lag: int = 0


@dataclass(frozen=True)
class Chain:
    case_id: str
    root_cause: str
    nodes: list[str]
    hops: int
    task: str
