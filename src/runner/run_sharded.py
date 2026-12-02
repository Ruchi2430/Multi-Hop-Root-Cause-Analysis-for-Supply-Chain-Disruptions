"""Run one experiment across several API keys in parallel.

Cases are split into contiguous shards by annotation_order and each shard is
given its own key and its own client. Because Groq applies rate limits per
key, N keys give roughly N times the throughput.

Each shard checkpoints to its own file, so a failed shard can be rerun without
repeating the others. Metrics are computed once over the merged result.

Usage:
    python -m src.runner.run_sharded --exp exp_01 --limit 100 --keys 5
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml
from dotenv import load_dotenv

from src.core.assertions import assert_gold_unchanged
from src.evaluation.metrics import evaluate
from src.reasoning.client import KeyInvalid, QuotaExhausted
from src.runner.pipelines import PIPELINES, _blank, build_context
from src.core.config import (apply_model_profile, assert_config_consumed,
                            science_config_hash)

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
CFG = ROOT / "config"
GOLD = ROOT / "data" / "processed" / "gold_200.parquet"
RAW = ROOT / "results" / "raw"
METRICS = ROOT / "results" / "metrics"

_print_lock = threading.Lock()


def log(msg: str) -> None:
    with _print_lock:
        print(msg, flush=True)


def _git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                       cwd=ROOT, stderr=subprocess.DEVNULL,
                                       text=True).strip()
    except Exception:                                       # noqa: BLE001
        return "nogit"





def _load(name: str) -> dict:
    return yaml.safe_load((CFG / f"{name}.yaml").read_text(encoding="utf-8"))


def collect_keys(n: int, ids: str | None = None) -> list[str]:
    """Key indices may be given explicitly, since exhausted keys must be
    skipped rather than assigned a shard that will immediately fail."""
    idx = [int(x) for x in ids.split(",")] if ids else list(range(1, n + 1))
    keys = [os.environ.get(f"GROQ_API_KEY_{i}") for i in idx]
    missing = [i for i, k in zip(idx, keys) if not k]
    if missing:
        raise RuntimeError(f"GROQ_API_KEY_{missing} not set in .env")
    return keys


def run_shard(shard_id: int, cases: pd.DataFrame, api_key: str,
              cfg: dict, model_cfg: dict, meta: dict, seed: int) -> Path:
    """Process one contiguous block of cases with one dedicated key."""
    out = RAW / f"{meta['exp_id']}_seed{seed}_shard{shard_id}.parquet"
    done: set[str] = set()
    if out.exists():
        prior = pd.read_parquet(out)
        # Only successful cases count as done. Treating an errored row as
        # complete would permanently skip it on resume, which is how a
        # rate-limited run silently becomes a corrupted result file.
        if "error" in prior:
            prior = prior[prior.error.isna()]
        done = set(prior.case_id)

    todo = [c for c in cases.itertuples() if c.case_id not in done]
    if not todo:
        log(f"  shard {shard_id}: already complete ({len(cases)} cases)")
        return out

    ctx = build_context({**cfg, "use_llm": True}, {**model_cfg, "api_key": api_key})
    rows, ok, failed = [], 0, 0

    lo = int(cases.annotation_order.min())
    hi = int(cases.annotation_order.max())
    log(f"  shard {shard_id}: cases {lo}-{hi}  ({len(todo)} to run)  key ...{api_key[-6:]}")

    for i, case in enumerate(todo, 1):
        try:
            r = PIPELINES[cfg["method"]](case, cfg, seed, ctx)
        except QuotaExhausted as exc:
            log(f"  shard {shard_id}: DAILY QUOTA EXHAUSTED after {i-1} cases "
                f"-- stopping this shard cleanly")
            if rows:
                _append(out, rows)
            raise
        except KeyInvalid as exc:
            log(f"  shard {shard_id}: KEY REJECTED (401) after {i-1} cases "
                f"-- key ...{api_key[-6:]} is invalid or expired")
            if rows:
                _append(out, rows)
            raise
        except Exception as exc:                            # noqa: BLE001
            r = _blank(case)
            r["error"] = f"{type(exc).__name__}: {exc}"
        ok += r["error"] is None
        failed += r["error"] is not None
        rows.append({**meta, "shard": shard_id, **r})
        if i % 5 == 0 or i == len(todo):
            _append(out, rows); rows = []
            log(f"  shard {shard_id}: {i}/{len(todo)}  ok={ok} failed={failed}")
    if rows:
        _append(out, rows)
    log(f"  shard {shard_id}: DONE  ok={ok} failed={failed}")
    return out


def _append(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    new = pd.DataFrame(rows)
    if path.exists():
        new = pd.concat([pd.read_parquet(path), new], ignore_index=True)
    new.to_parquet(path, index=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--limit", type=int, default=100,
                    help="first N cases by annotation_order")
    ap.add_argument("--slice", choices=["first", "second", "all"],
                    default="first",
                    help="which half of the gold set: 'first' is the "
                         "development set every decision was made on; "
                         "'second' is the untouched confirmatory hold-out")
    ap.add_argument("--keys", type=int, default=5)
    ap.add_argument("--key-ids", help="explicit key indices, e.g. 6,7,8,9,10")
    args = ap.parse_args()

    cfg = _load(f"experiments/{args.exp}")
    model_cfg = _load("model")
    if cfg["method"] not in PIPELINES:
        raise NotImplementedError(f"method '{cfg['method']}' not implemented")
    # Refuse a config whose declared ablation nothing implements: it would run
    # cleanly and report the unablated result as the ablation.
    assert_config_consumed(args.exp, cfg)

    assert_gold_unchanged(GOLD)
    gold = pd.read_parquet(GOLD).sort_values("annotation_order")
    if args.slice == "second":
        # Cases 101-200. Every tuning decision in this study -- D-014's added
        # edge, the near-tie rescaling, max_hops = 3, the 0.90 confidence
        # threshold -- was made while looking at the FIRST hundred. Those
        # figures are therefore development results, optimistically biased by
        # construction. This half has been touched by nothing but EXP-00, so a
        # run over it is confirmatory: whatever it reports was not tuned for.
        subset = gold.tail(args.limit).reset_index(drop=True)
    elif args.slice == "all":
        subset = gold.reset_index(drop=True)
    else:
        subset = gold.head(args.limit).reset_index(drop=True)

    keys = collect_keys(args.keys, args.key_ids)
    args.keys = len(keys)
    shards = [subset.iloc[i::1][j * (len(subset) // args.keys):
                                (j + 1) * (len(subset) // args.keys)]
              for i, j in zip([0] * args.keys, range(args.keys))]
    # contiguous blocks: 1-20, 21-40, ...
    size = len(subset) // args.keys
    shards = [subset.iloc[j * size:(j + 1) * size if j < args.keys - 1 else len(subset)]
              for j in range(args.keys)]

    model_cfg = apply_model_profile(cfg, model_cfg)
    # Held-out results are written under a distinct id so they can never be
    # merged with, or mistaken for, the development run on the first hundred.
    exp_out = args.exp + ("_holdout" if args.slice == "second" else "")
    meta = {"exp_id": exp_out, "seed": args.seed, "git_commit": _git_sha(),
            "config_hash": science_config_hash(), "model_version": model_cfg["model"],
            "prompt_version": "v1.0",
            "run_started": datetime.now(timezone.utc).isoformat()}

    print(f"\n{'='*66}")
    print(f"{args.exp}  seed={args.seed}  model={model_cfg['model']}")
    print(f"{len(subset)} cases across {args.keys} keys, {size} per shard")
    print(f"{'='*66}")

    # Build the embedding index once in the main thread. lru_cache is not
    # safe against several threads racing on a cold cache, and five workers
    # would otherwise each load the model and embed the pool separately.
    if cfg["method"] == "vector_rag":
        print("\npre-warming embedding index (once, shared by all shards)...")
        build_context(cfg, model_cfg)
        print("index ready\n")

    paths = []
    with ThreadPoolExecutor(max_workers=args.keys) as pool:
        futures = {pool.submit(run_shard, j + 1, shards[j], keys[j],
                               cfg, model_cfg, meta, args.seed): j
                   for j in range(args.keys)}
        for fut in as_completed(futures):
            paths.append(fut.result())

    # ---- merge -------------------------------------------------------
    df = pd.concat([pd.read_parquet(p) for p in sorted(paths)], ignore_index=True)
    df = df.drop_duplicates("case_id").sort_values("annotation_order") \
        if "annotation_order" in df else df.drop_duplicates("case_id")
    # Shards resumed after a config edit would otherwise be merged silently
    # into one file carrying two provenance stamps, with nothing downstream
    # noticing. Refuse instead: either the edit was output-affecting, in which
    # case those cases must be rerun, or it was not, in which case the stamp
    # is scoped wrongly and science_config_hash needs fixing.
    stamps = sorted(df.config_hash.dropna().unique())
    if len(stamps) > 1:
        raise AssertionError(
            f"{args.exp} seed {args.seed} mixes {len(stamps)} config stamps "
            f"{df.config_hash.value_counts().to_dict()}. Delete the shard "
            f"files carrying the stale stamp and rerun those cases.")

    merged = RAW / f"{exp_out}_seed{args.seed}.parquet"
    df.to_parquet(merged, index=False)
    print(f"\nmerged {len(df)} rows -> {merged}  config {stamps[0]}")

    # ---- evaluate ----------------------------------------------------
    res = evaluate(df)
    METRICS.mkdir(parents=True, exist_ok=True)
    (METRICS / f"{exp_out}_seed{args.seed}.json").write_text(
        json.dumps({"meta": meta, "n_cases": len(df), "metrics": res},
                   indent=2, default=str))
    _report(args.exp, args.seed, res, df, model_cfg)


def _report(exp_id: str, seed: int, res: dict, df: pd.DataFrame,
            model_cfg: dict) -> None:
    a, b, f = res["task_a"], res["task_b"], res["faithfulness"]
    # Floor on THIS subset, not the full 200-case floor.
    vc = df.true_label.value_counts()
    floor_a = 100 * vc.max() / len(df)
    sub = df[df.task == "AB"]
    floor_b = 100 * sub.true_label.value_counts().max() / len(sub) if len(sub) else float("nan")

    print(f"\n{'='*66}\n{exp_id}  seed={seed}  n={len(df)}\n{'='*66}")
    print(f"TASK A   n={a['n']}   subset floor {floor_a:.2f}%")
    print(f"  acc@1            {100*a['acc@1']:6.2f}%   "
          f"({100*a['acc@1']-floor_a:+.2f} vs floor)")
    print(f"  acc@3            {100*a['acc@3']:6.2f}%")
    print(f"  macro F1         {a['macro_f1']:6.3f}")
    if b["n"]:
        print(f"\nTASK B   n={b['n']}   subset floor {floor_b:.2f}%")
        print(f"  path F1          {b['path_f1']:6.3f}")
        print(f"  exact match      {100*b['exact_match']:6.2f}%")
        print(f"  directional      {b['directional_accuracy']:6.3f}")
        print(f"  hop completeness {b['hop_completeness']:6.3f}")
    print(f"\nFAITHFULNESS")
    print(f"  grounding rate   {f['grounding_rate']:6.3f}")
    print(f"  invented nodes   {f['n_invented_nodes']}")
    print(f"  abstained        {res['abstention']['n_abstained']}")
    print(f"  ECE              {res['calibration']['ece']:6.3f}")
    print(f"\nPER CLASS")
    for c, v in a["per_class"].items():
        print(f"  {c:<26} n={v['n']:>3}  P={v['precision']:.2f} "
              f"R={v['recall']:.2f} F1={v['f1']:.2f}")
    print(f"\nDEPTH BANDS")
    for band, v in res["depth_bands"].items():
        print(f"  {band} hops   n={v['n']:>3}  acc@1={100*v['acc@1']:6.2f}%")

    e = res["efficiency"]
    pt = int(df.prompt_tokens.sum()); ct = int(df.completion_tokens.sum())
    pr = model_cfg.get("pricing_per_1m_tokens", {})
    cost = (pt * pr.get("input", 0) + ct * pr.get("output", 0)) / 1e6
    print(f"\nEFFICIENCY")
    print(f"  mean latency     {e['mean_latency_s']:6.2f} s/case")
    print(f"  prompt tokens    {pt:,}")
    print(f"  completion       {ct:,}")
    print(f"  total tokens     {pt+ct:,}")
    print(f"  estimated cost   ${cost:.4f}")
    print(f"  errors           {e['n_errors']}")
    if e["n_errors"]:
        print("\nERROR SAMPLE")
        for msg in df[df.error.notna()].error.head(3):
            print(f"  {msg[:110]}")


if __name__ == "__main__":
    main()
