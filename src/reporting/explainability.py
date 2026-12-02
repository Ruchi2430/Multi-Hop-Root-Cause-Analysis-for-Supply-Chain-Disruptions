"""Counterfactual path ablation: which chain steps carry the diagnosis (plan W8).

A chain of four nodes is offered to a reader as the explanation. That invites a
question the accuracy metrics cannot answer: **is every step load-bearing, or
would the same root cause have been chosen with some of them removed?** A step
that changes nothing is decoration, and presenting it as evidence overstates
what the system established.

Method. For each case the framework answered correctly, every non-terminal node
in the retrieved path is suppressed in turn -- removed from the activated set so
no path may use it -- and retrieval is re-run. Three outcomes:

  CRITICAL    no path survives, or the root changes. The step carries the
              diagnosis; without it the conclusion is unreachable or different.
  REROUTED    a different path reaches the same root. The step was sufficient
              but not necessary -- the graph had an alternative.
  INERT       the same path and root survive. Suppression changed nothing, so
              the step was not doing work for this case.

This is a *retrieval* counterfactual and deliberately calls no model: it isolates
what the graph contributes, leaving the model's selection fixed. Running it
through the model as well would confound the two.

Plan SS15 registers a stratified sample of 50 cases as sufficient to characterise
which steps carry the diagnosis; the default here matches that.

Usage:
    python -m src.reporting.explainability
    python -m src.reporting.explainability --exp exp_06 --n 50
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import pandas as pd

from src.graph.nodes import NodeActivator, ROOT_TO_LABEL
from src.retrieval.traverse import CausalGraph, TERMINAL, retrieve_paths
from src.runner.score import merge

ROOT = Path(__file__).resolve().parents[2]
GOLD = ROOT / "data" / "processed" / "gold_200.parquet"
CORPUS = ROOT / "data" / "processed" / "graph_corpus.parquet"
OUT = ROOT / "results" / "tables"

OUTCOMES = ["CRITICAL", "REROUTED", "INERT"]


def ablate_case(case, graph, activator, cfg: dict) -> list[dict]:
    """Suppress each step of the winning path in turn and re-retrieve."""
    active = set(activator.activate(case))
    base = retrieve_paths(graph, active, **cfg)
    if not base:
        return []
    top = base[0]
    out = []
    for node in top.nodes:
        if node == TERMINAL:
            continue                      # the symptom is not a step to remove
        paths = retrieve_paths(graph, active - {node}, **cfg)
        if not paths:
            outcome = "CRITICAL"
        elif paths[0].root != top.root:
            outcome = "CRITICAL"
        elif [p.nodes for p in paths][0] == top.nodes:
            outcome = "INERT"
        else:
            outcome = "REROUTED"
        out.append({"case_id": case.case_id, "node": node,
                    "position": top.nodes.index(node),
                    "hops": top.hops, "root": top.root, "outcome": outcome,
                    "new_root": paths[0].root if paths else None})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", default="exp_06")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=50,
                    help="stratified sample size (plan SS15 registers 50)")
    args = ap.parse_args()

    cfg = {"max_hops": 5, "beam": 20, "min_weight": 0.1, "fanout_cap": 50}
    graph = CausalGraph.load()
    activator = NodeActivator().fit(pd.read_parquet(CORPUS))

    res = merge(args.exp, args.seed).set_index("case_id")
    correct = res[res.pred_label == res.true_label]

    gold = pd.read_parquet(GOLD).set_index("case_id")
    pool = gold.loc[[c for c in correct.index if c in gold.index]]

    # Stratify by derived label so a class does not dominate the sample.
    per = max(1, args.n // pool.derived_label.nunique())
    sample = (pool.groupby("derived_label", group_keys=False)
                  .apply(lambda g: g.sample(min(len(g), per), random_state=20260930)))
    sample = sample.head(args.n)

    rows: list[dict] = []
    for case in sample.reset_index().itertuples():
        rows += ablate_case(case, graph, activator, cfg)

    if not rows:
        raise SystemExit("no paths retrieved for the sampled cases")

    df = pd.DataFrame(rows)
    counts = Counter(df.outcome)
    total = len(df)

    print(f"\n{'=' * 70}")
    print(f"COUNTERFACTUAL PATH ABLATION   {args.exp} seed {args.seed}")
    print(f"{len(sample)} correctly-answered cases, {total} chain steps suppressed")
    print(f"{'=' * 70}\n")
    for o in OUTCOMES:
        c = counts.get(o, 0)
        print(f"  {o:<10} {c:>4}  {100*c/total:>5.1f}%")

    print(f"\nBY NODE  (which steps carry the diagnosis)")
    print(f"  {'node':<24}{'steps':>7}" + "".join(f"{o[:9]:>11}" for o in OUTCOMES))
    for node, g in df.groupby("node"):
        line = f"  {node:<24}{len(g):>7}"
        for o in OUTCOMES:
            n = int((g.outcome == o).sum())
            line += f"{n:>5} {100*n/len(g):>4.0f}%"
        print(line)

    print(f"\nBY POSITION IN THE CHAIN  (0 = root)")
    for pos, g in df.groupby("position"):
        crit = 100 * (g.outcome == "CRITICAL").mean()
        print(f"  position {pos}: {len(g):>3} steps, {crit:>5.1f}% critical")

    md = ["# Counterfactual Path Ablation", "",
          "*Generated by `python -m src.reporting.explainability`. Do not edit.*",
          "",
          "Each non-terminal node of the winning path is suppressed in turn and "
          "retrieval re-run. This is a retrieval counterfactual and calls no "
          "model, so it isolates what the graph contributes.", "",
          "| Outcome | Meaning |", "|---|---|",
          "| CRITICAL | no path survives, or the root changes — the step carries the diagnosis |",
          "| REROUTED | a different path reaches the same root — sufficient but not necessary |",
          "| INERT | same path and root survive — the step did no work for this case |",
          "",
          f"{args.exp}, seed {args.seed}: {len(sample)} correctly-answered cases, "
          f"{total} steps suppressed.", "",
          "| Outcome | Steps | Share |", "|---|---:|---:|"]
    md += [f"| {o} | {counts.get(o,0)} | {100*counts.get(o,0)/total:.1f}% |"
           for o in OUTCOMES]
    md += ["", "## By node", "",
           "| Node | Steps | " + " | ".join(OUTCOMES) + " |",
           "|---|---:|" + "|".join(["---:"] * len(OUTCOMES)) + "|"]
    for node, g in df.groupby("node"):
        md.append(f"| `{node}` | {len(g)} | " + " | ".join(
            f"{int((g.outcome==o).sum())} ({100*(g.outcome==o).mean():.0f}%)"
            for o in OUTCOMES) + " |")

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "EXPLAINABILITY.md").write_text("\n".join(md), encoding="utf-8")
    df.to_csv(OUT / "explainability_steps.csv", index=False)
    (OUT / "explainability.json").write_text(json.dumps(
        {"exp": args.exp, "seed": args.seed, "n_cases": len(sample),
         "n_steps": total, "outcomes": dict(counts)}, indent=2), encoding="utf-8")
    print(f"\nwritten to results/tables/EXPLAINABILITY.md")


if __name__ == "__main__":
    main()
