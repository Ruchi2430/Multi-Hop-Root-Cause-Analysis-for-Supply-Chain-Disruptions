"""Backward multi-hop path retrieval over the causal graph.

No language model is involved. Given an observed symptom and the set of node
types a case's evidence supports, this enumerates admissible causal paths
running backwards to a root candidate and ranks them by accumulated edge
evidence.

Three constraints govern the search:

  temporal precedence   a cause must be able to precede its effect; enforced
                        by the ontology's edge directions and lags
  cycle guard           the graph contains a feedback loop by design
                        (stockout -> censored demand -> understated forecast
                        -> replenishment failure -> stockout), so a visited
                        set is mandatory or traversal will not terminate
  fan-out cap [D-011]   expansion from any node is limited to its highest
                        weighted incoming edges

`recall@k` is measured here, before any prompt is written. If the correct
path is not among the retrieved candidates, no amount of prompting recovers
it, and the Week 4 gate exists to catch that.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GRAPH_PATH = ROOT / "data" / "processed" / "causal_graph.json"

TERMINAL = "ExtendedStockout"


@dataclass
class Path_:
    nodes: list[str]          # ordered, root first, terminal last
    edges: list[str]          # edge ids, aligned with node transitions
    score: float              # product of edge weights
    root: str

    @property
    def hops(self) -> int:
        return len(self.nodes) - 1


class CausalGraph:
    """Type-level weighted graph loaded from the build artefact."""

    def __init__(self, spec: dict, uniform_weights: bool = False):
        self.spec = spec
        self.edges = spec["edges"]
        if uniform_weights:
            # ABL-06. Strips the statistical signal while keeping the edge set
            # byte-identical, so the ablation isolates what the estimated
            # weights contribute to ranking and nothing else.
            #
            # Safe to do here rather than at build time because no edge in the
            # graph has weight below `min_edge_weight` (the lowest is 1.0), so
            # flattening to 1.0 cannot newly admit an edge that the weighted
            # condition excluded. Verified against the build artefact.
            for e in self.edges:
                e["weight_estimated"] = e["weight"]
                e["weight"] = 1.0
        self.edge_ids = {e["edge_id"] for e in self.edges}
        self.roots = set(spec["root_candidates"])
        self._incoming: dict[str, list[dict]] = {}
        for e in self.edges:
            self._incoming.setdefault(e["target"], []).append(e)
        for t in self._incoming:
            self._incoming[t].sort(key=lambda e: -e["weight"])

    @classmethod
    def load(cls, path: Path = GRAPH_PATH,
             uniform_weights: bool = False) -> "CausalGraph":
        if not path.exists():
            raise RuntimeError("causal graph missing. Run: python -m src.graph.build")
        return cls(json.loads(path.read_text()), uniform_weights=uniform_weights)

    def incoming(self, node: str, active: set[str], min_weight: float,
                 fanout_cap: int) -> list[dict]:
        """Edges into `node` whose source the case's evidence supports."""
        out = [e for e in self._incoming.get(node, [])
               if e["source"] in active and e["weight"] >= min_weight]
        return out[:fanout_cap]

    def is_root(self, node: str) -> bool:
        return node in self.roots


def retrieve_paths(graph: CausalGraph, active: set[str], *,
                   max_hops: int = 5, beam: int = 20,
                   min_weight: float = 0.1, fanout_cap: int = 50) -> list[Path_]:
    """Enumerate candidate causal paths backwards from the symptom."""
    if TERMINAL not in active:
        return []

    # frontier entries are (current node, reversed node list, edge ids, score)
    frontier = [(TERMINAL, [TERMINAL], [], 1.0)]
    complete: list[Path_] = []

    for _ in range(max_hops):
        scored = []
        for node, chain, eids, score in frontier:
            for e in graph.incoming(node, active, min_weight, fanout_cap):
                src = e["source"]
                if src in chain:
                    continue                      # cycle guard
                cand = (src, [src] + chain, [e["edge_id"]] + eids,
                        score * e["weight"])
                scored.append(cand)
                if graph.is_root(src):
                    complete.append(Path_(cand[1], cand[2], cand[3], src))
        if not scored:
            break
        frontier = sorted(scored, key=lambda x: -x[3])[:beam]

    return sorted(complete, key=lambda p: -p.score)


def is_near_tie(paths: list[Path_], gap: float = 0.10) -> bool:
    """Top two candidates within `gap` of each other [D-006]."""
    return len(paths) >= 2 and abs(paths[0].score - paths[1].score) < gap


def recall_at_k(cases, activator, graph, reference_root_of, k: int = 10,
                **kw) -> dict:
    """GATE 2. Is the correct root among the top-k retrieved paths?

    Below 0.50 the graph is wrong and the generative layer must not be built
    on top of it.
    """
    hit, none_retrieved, total = 0, 0, 0
    for case in cases.itertuples():
        active = set(activator.activate(case))
        paths = retrieve_paths(graph, active, **kw)[:k]
        total += 1
        if not paths:
            none_retrieved += 1
            continue
        if reference_root_of(case) in {p.root for p in paths}:
            hit += 1
    return {"recall_at_k": hit / total if total else 0.0,
            "k": k, "n": total, "no_path_retrieved": none_retrieved}


def recall_at_k_capped_and_uncapped(cases, activator, graph, reference_root_of,
                                    k: int = 10, fanout_cap: int = 50,
                                    **kw) -> dict:
    """Recall@k with and without the fan-out cap, as the plan requires (SS9.5).

    The cap (D-011) limits expansion from any node to its highest-weighted
    incoming edges. Reporting recall only under the cap leaves a reader unable
    to tell a retrieval ceiling imposed by the GRAPH from one imposed by that
    engineering choice: if uncapped recall is higher, the cap is discarding
    correct paths and is a tuning decision with a cost; if the two agree, the
    ceiling is the ontology's and the cap is free.

    An effectively infinite cap is used for the uncapped arm rather than
    removing the code path, so the two arms differ in exactly one parameter.
    """
    kw.pop("fanout_cap", None)
    capped = recall_at_k(cases, activator, graph, reference_root_of, k=k,
                         fanout_cap=fanout_cap, **kw)
    uncapped = recall_at_k(cases, activator, graph, reference_root_of, k=k,
                           fanout_cap=10 ** 9, **kw)
    return {"k": k, "n": capped["n"],
            "capped": {"fanout_cap": fanout_cap,
                       "recall_at_k": capped["recall_at_k"],
                       "no_path_retrieved": capped["no_path_retrieved"]},
            "uncapped": {"fanout_cap": None,
                         "recall_at_k": uncapped["recall_at_k"],
                         "no_path_retrieved": uncapped["no_path_retrieved"]},
            "cost_of_cap": uncapped["recall_at_k"] - capped["recall_at_k"]}
