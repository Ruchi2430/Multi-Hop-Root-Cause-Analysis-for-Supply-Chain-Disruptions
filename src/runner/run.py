"""Experiment runner with per-case checkpointing.

Results are written one case at a time, so a run that dies at case 87 resumes
at 88 rather than restarting. Every row carries the commit hash, config hash,
model version and seed, so any number can be traced back to what produced it.

Usage:
    python -m src.runner.run --exp exp_00
    python -m src.runner.run --exp exp_01 --seed 42
    python -m src.runner.run --tier 1
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml
from tqdm import tqdm

from src.core.assertions import assert_gold_unchanged
from src.evaluation.metrics import evaluate, summary_row
from src.runner.pipelines import PIPELINES, build_context
from src.core.config import assert_config_consumed, science_config_hash

ROOT = Path(__file__).resolve().parents[2]
CFG = ROOT / "config"
GOLD = ROOT / "data" / "processed" / "gold_200.parquet"
RAW = ROOT / "results" / "raw"
METRICS = ROOT / "results" / "metrics"

TIERS = {
    1: ["exp_00", "exp_01", "exp_02", "exp_03", "exp_04", "exp_05", "exp_06",
        "abl_01"],
    2: ["exp_00", "exp_01", "exp_02", "exp_03", "exp_04", "exp_05", "exp_06",
        "abl_01", "exp_07", "exp_08"],
}
IMPLEMENTED = set(PIPELINES)


def _git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
            stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:                                      # noqa: BLE001
        return "nogit"





def _load(name: str) -> dict:
    return yaml.safe_load((CFG / f"{name}.yaml").read_text(encoding="utf-8"))


def run_experiment(exp_id: str, seed: int, *, limit: int | None = None) -> Path:
    cfg = _load(f"experiments/{exp_id}")
    model_cfg = _load("model")
    assert_config_consumed(exp_id, cfg)
    method = cfg["method"]

    if method not in IMPLEMENTED:
        raise NotImplementedError(
            f"{exp_id} uses method '{method}', which is not implemented yet. "
            f"Implemented: {sorted(IMPLEMENTED)}")

    assert_gold_unchanged(GOLD)                            # D-005 / freeze check
    gold = pd.read_parquet(GOLD).sort_values("annotation_order")
    if limit:
        # Same contiguous block the sharded runner uses, so subset results
        # from either runner are directly comparable.
        gold = gold.head(limit)

    out = RAW / f"{exp_id}_seed{seed}.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    done: set[str] = set()
    if out.exists():
        prior = pd.read_parquet(out)
        if "error" in prior:
            prior = prior[prior.error.isna()]
        done = set(prior.case_id)
        print(f"  resuming: {len(done)} cases already complete")

    meta = {"exp_id": exp_id, "seed": seed, "git_commit": _git_sha(),
            "config_hash": science_config_hash(),
            "model_version": model_cfg["model"] if cfg.get("use_llm") else "none",
            "prompt_version": "v1.0" if cfg.get("use_llm") else "none",
            "run_started": datetime.now(timezone.utc).isoformat()}

    # ABL-08 swaps the model via a named profile in model.yaml.
    if cfg.get("model_profile"):
        prof = model_cfg.get(cfg["model_profile"])
        if not prof:
            raise KeyError(f"model_profile '{cfg['model_profile']}' not in model.yaml")
        model_cfg = {**model_cfg, **prof}
        meta["model_version"] = model_cfg["model"]
        print(f"  model profile '{cfg['model_profile']}' -> {model_cfg['model']}")

    ctx = build_context(cfg, model_cfg)
    rows = []
    todo = [c for c in gold.itertuples() if c.case_id not in done]

    for case in tqdm(todo, desc=f"{exp_id} seed={seed}", unit="case"):
        try:
            r = PIPELINES[method](case, cfg, seed, ctx)
        except Exception as exc:                            # noqa: BLE001
            from src.runner.pipelines import _blank
            r = _blank(case)
            r["error"] = f"{type(exc).__name__}: {exc}"
        rows.append({**meta, **r})
        if len(rows) >= 10:                                 # flush periodically
            _append(out, rows); rows = []
    if rows:
        _append(out, rows)

    df = pd.read_parquet(out)
    res = evaluate(df)
    METRICS.mkdir(parents=True, exist_ok=True)
    (METRICS / f"{exp_id}_seed{seed}.json").write_text(
        json.dumps({"meta": meta, "metrics": res}, indent=2, default=str))
    _report(exp_id, seed, res, df)
    return out


def _append(path: Path, rows: list[dict]) -> None:
    new = pd.DataFrame(rows)
    if path.exists():
        new = pd.concat([pd.read_parquet(path), new], ignore_index=True)
    new.to_parquet(path, index=False)


def _report(exp_id: str, seed: int, res: dict, df: pd.DataFrame) -> None:
    a, b = res["task_a"], res["task_b"]
    print(f"\n{'='*62}\n{exp_id}  seed={seed}\n{'='*62}")
    print(f"TASK A  n={a['n']}   floor 21.50%")
    print(f"  acc@1            {100*a['acc@1']:6.2f}%"
          f"   ({'above' if 100*a['acc@1'] > 21.5 else 'AT OR BELOW'} floor)")
    print(f"  acc@3            {100*a['acc@3']:6.2f}%")
    print(f"  macro F1         {a['macro_f1']:6.3f}")
    if b["n"]:
        print(f"\nTASK B  n={b['n']}   floor 28.00%")
        print(f"  path F1          {b['path_f1']:6.3f}")
        print(f"  exact match      {100*b['exact_match']:6.2f}%")
        print(f"  directional      {b['directional_accuracy']:6.3f}")
    f = res["faithfulness"]
    print(f"\nFAITHFULNESS")
    print(f"  grounding rate   {f['grounding_rate']:6.3f}"
          if f["grounding_rate"] == f["grounding_rate"] else
          "  grounding rate      n/a")
    print(f"  invented nodes   {f['n_invented_nodes']}")
    print(f"  abstained        {res['abstention']['n_abstained']}")
    print(f"\nPER CLASS")
    for c, v in a["per_class"].items():
        print(f"  {c:<26} n={v['n']:>3}  P={v['precision']:.2f} "
              f"R={v['recall']:.2f} F1={v['f1']:.2f}")
    print(f"\nDEPTH BANDS")
    for band, v in res["depth_bands"].items():
        print(f"  {band} hops   n={v['n']:>3}  acc@1={100*v['acc@1']:5.2f}%")
    e = res["efficiency"]
    print(f"\nEFFICIENCY  latency {e['mean_latency_s']:.2f}s/case  "
          f"tokens {e['total_tokens']:,}  errors {e['n_errors']}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Run one or more experiments.")
    ap.add_argument("--exp", help="experiment id, e.g. exp_00")
    ap.add_argument("--seed", type=int, help="single seed; default is all configured")
    ap.add_argument("--tier", type=int, choices=[1, 2], help="run a whole tier")
    ap.add_argument("--limit", type=int, help="first N cases only, for smoke testing")
    args = ap.parse_args()

    ids = TIERS[args.tier] if args.tier else ([args.exp] if args.exp else [])
    if not ids:
        ap.error("give --exp or --tier")

    summaries = []
    for exp_id in ids:
        cfg = _load(f"experiments/{exp_id}")
        if cfg["method"] not in IMPLEMENTED:
            print(f"\n-- skipping {exp_id}: method '{cfg['method']}' not implemented yet")
            continue
        for seed in ([args.seed] if args.seed else cfg["seeds"]):
            run_experiment(exp_id, seed, limit=args.limit)
            res = json.loads((METRICS / f"{exp_id}_seed{seed}.json").read_text())
            summaries.append(summary_row(exp_id, seed, res["metrics"]))

    if summaries:
        s = pd.DataFrame(summaries)
        METRICS.mkdir(parents=True, exist_ok=True)
        s.to_csv(METRICS / "summary.csv", index=False)
        print(f"\n{'='*62}\nSUMMARY\n{'='*62}")
        cols = ["exp_id", "seed", "acc@1", "acc@3", "macro_f1",
                "path_f1", "grounding", "tokens", "errors"]
        print(s[[c for c in cols if c in s]].to_string(index=False))


if __name__ == "__main__":
    sys.exit(main())
