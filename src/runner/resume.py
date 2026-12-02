"""Finish a sharded run using whatever daily allowance is left.

`run_sharded` splits cases into one contiguous block per key and keeps that
assignment for the whole run. That is the right layout for a fresh run, but it
cannot recover from the free tier's failure mode: keys exhaust their daily
token allowance at different times, so a run ends with some blocks complete,
some half done, and a set of surviving keys that no longer matches the split.

This driver keeps the same shard files -- so resume state accumulates in one
place and the provenance guard still applies -- but reassigns keys to whichever
shards still have work, round after round, until the cases are done or nothing
is left to spend. A case that failed is treated as outstanding, not as done.

Usage:
    python -m src.runner.resume --exp exp_06 --seed 43 --limit 100
    python -m src.runner.resume --exp exp_06 --seed 43 --dry-run
"""
from __future__ import annotations

import argparse
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from src.core.assertions import assert_gold_unchanged
from src.core.config import (apply_model_profile, assert_config_consumed,
                            science_config_hash)
from src.reasoning.client import KeyInvalid, QuotaExhausted
from src.runner.pipelines import build_context
from src.runner.run_sharded import RAW, _git_sha, _load, log, run_shard

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
GOLD = ROOT / "data" / "processed" / "gold_200.parquet"

# Roughly what one case costs on the heaviest condition. A key with less than
# this cannot contribute at all, so it is not worth a worker.
PER_CASE_TOKENS = 7000


def key_indices() -> list[int]:
    return sorted(int(k.rsplit("_", 1)[1]) for k in os.environ
                  if re.fullmatch(r"GROQ_API_KEY_\d+", k))


def probe(i: int, per_case: int = PER_CASE_TOKENS) -> tuple[int, int]:
    """DEPRECATED. Kept only because fill_one imports it.

    Do not use this to plan a run. The daily counter is charged the RESERVED
    size of a request -- prompt plus max_tokens -- not the tokens the model
    actually generates. A probe asking for a large completion therefore spends
    that whole amount out of the daily allowance while producing a few words,
    and a sweep of such probes across every key can consume a large share of a
    day's budget. Measuring the remaining allowance this way destroys the thing
    being measured.
    """
    from groq import Groq
    try:
        Groq(api_key=os.environ[f"GROQ_API_KEY_{i}"]).chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[{"role": "user", "content": "hi"}],
            max_tokens=min(per_case, 16))
        return i, 200_000
    except Exception as exc:                                    # noqa: BLE001
        s = str(exc)
        m = re.search(r"Limit (\d+), Used (\d+)", s)
        if m and ("per day" in s or "TPD" in s):
            return i, max(0, int(m.group(1)) - int(m.group(2)))
        return i, 0 if ("per day" in s or "TPD" in s) else 200_000


def usable_keys(per_case: int = PER_CASE_TOKENS) -> list[int]:
    """Every configured key, in order, without probing.

    There is deliberately no availability check. Probing costs real allowance
    (see `probe`), and its answer is unreliable anyway: a key with a few tokens
    left serves a tiny probe and then refuses the first real case. The shard
    loop already treats exhaustion as "take the next key", so attempting the
    work IS the test, and it is both free and accurate.
    """
    return key_indices()


def select_keys(ids: str | None) -> list[int]:
    """Restrict this run to an explicit subset of keys.

    Needed when several experiments run at once: without disjoint key sets they
    all draw from the same pool and collide on the per-minute ceiling, each
    backing off while holding a worker idle. Splitting the keys gives each
    experiment its own lane.

    Note what this does NOT do. Both Groq ceilings are enforced per
    organisation, and these keys resolve to about ten accounts, so dividing the
    keys divides the request rate but not the daily token budget. Parallelism
    helps while the per-minute limit is the binding one; it cannot create
    allowance that the day does not have.
    """
    if not ids:
        return key_indices()
    want = [int(x) for x in ids.split(",")]
    have = set(key_indices())
    missing = [i for i in want if i not in have]
    if missing:
        raise RuntimeError(f"GROQ_API_KEY_{missing} not set in .env")
    return want


def shard_plan(subset: pd.DataFrame, n: int) -> list[pd.DataFrame]:
    """The same contiguous split run_sharded uses, so files line up."""
    size = len(subset) // n
    return [subset.iloc[j * size:(j + 1) * size if j < n - 1 else len(subset)]
            for j in range(n)]


def completed(exp: str, seed: int) -> set[str]:
    """Every case with a successful row, across ALL shard files of this run.

    Deliberately not per-shard. Reading only the shard's own file ties the
    resume to the shard count the run started with: change it to get more
    workers and cases already finished under the old layout look outstanding
    under the new one, so they are paid for twice. Taking the union means the
    split can be changed freely between passes, which is what allows a run to
    be widened when more keys become available.
    """
    done: set[str] = set()
    for f in RAW.glob(f"{exp}_seed{seed}_shard*.parquet"):
        df = pd.read_parquet(f)
        if "error" in df:
            df = df[df.error.isna()]
        done |= set(df.case_id)
    return done


def outstanding(shard: pd.DataFrame, done: set[str]) -> set[str]:
    """Cases in this shard with no successful row yet, anywhere in the run."""
    return set(shard.case_id) - done


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--slice", choices=["first", "second", "all"],
                    default="first",
                    help="which half of the gold set: 'first' is the "
                         "development set every decision was made on; "
                         "'second' is the untouched confirmatory hold-out")
    ap.add_argument("--shards", type=int, default=5,
                    help="must match the original run's key count")
    ap.add_argument("--rounds", type=int, default=6)
    ap.add_argument("--key-ids",
                    help="restrict to these key indices, e.g. 1,2,3,4,5 -- use "
                         "disjoint sets when running experiments in parallel")
    ap.add_argument("--per-case", type=int, default=PER_CASE_TOKENS,
                    help="approximate tokens one case of this condition costs; "
                         "sets how much headroom a key needs to be given work. "
                         "EXP-01 runs about 3500, EXP-06 about 7000.")
    ap.add_argument("--wait-s", type=int, default=300,
                    help="pause when every key is spent. The daily limit is a "
                         "rolling window that releases continuously -- the 429 "
                         "body quotes waits of around 12 minutes -- so waiting "
                         "recovers capacity where giving up does not.")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg, model_cfg = _load(f"experiments/{args.exp}"), _load("model")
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
    shards = shard_plan(subset, args.shards)

    model_cfg = apply_model_profile(cfg, model_cfg)
    # Held-out results are written under a distinct id so they can never be
    # merged with, or mistaken for, the development run on the first hundred.
    exp_out = args.exp + ("_holdout" if args.slice == "second" else "")
    meta = {"exp_id": exp_out, "seed": args.seed, "git_commit": _git_sha(),
            "config_hash": science_config_hash(),
            "model_version": model_cfg["model"], "prompt_version": "v1.0",
            "run_started": datetime.now(timezone.utc).isoformat()}

    # Warm the embedding index here, in the main thread, exactly as a fresh
    # sharded run does. `_load_index` is an lru_cache of size 1 and is not safe
    # against several threads racing on a cold cache: each worker would load
    # the sentence-transformer model and embed the whole retrieval pool
    # separately. This is pure setup and calls no model API.
    if cfg["method"] == "vector_rag":
        print("pre-warming embedding index (once, shared by all shards)...")
        build_context(cfg, model_cfg)
        print("index ready")

    for rnd in range(1, args.rounds + 1):
        done = completed(exp_out, args.seed)
        todo = {j: outstanding(shards[j], done) for j in range(args.shards)}
        todo = {j: c for j, c in todo.items() if c}
        left = sum(len(c) for c in todo.values())
        if not left:
            print(f"\n{args.exp} seed {args.seed}: complete, nothing outstanding")
            return

        keys = select_keys(args.key_ids)
        print(f"\n--- round {rnd}: {left} cases outstanding in "
              f"{len(todo)} shards, {len(keys)} keys usable ---")
        for j, c in sorted(todo.items()):
            print(f"    shard {j+1}: {len(c)} cases")
        if args.dry_run:
            print(f"    keys: {keys}")
            return
        # Progress is measured, not inferred from key availability. Since keys
        # are no longer probed (probing spends the allowance it measures), the
        # list is never empty, so "no keys left" can no longer be the signal to
        # wait. Without this the loop spins through every round in seconds,
        # never pausing for the rolling window, and a driver that allows N
        # attempts burns all N without doing any work -- which is exactly how a
        # run stops short of 100 while reporting no error.
        before = len(done)

        # Keys are drawn from a shared pool rather than assigned up front.
        #
        # Assigning key[i] to the i-th shard looks equivalent but is not: when
        # only two shards still have work, only the first two keys are ever
        # tried. If those two are spent the round fails instantly while every
        # other key sits idle, and because the probe is a weaker test than a
        # real request ("usable" only means one small call was accepted), that
        # can repeat for round after round. This is exactly how the run stalled
        # at roughly one case per attempt with sixteen keys reported usable.
        #
        # Drawing from a pool means a shard that exhausts a key immediately
        # takes the next one, so a round ends only when the shard is done or
        # the pool is genuinely empty.
        available = list(keys)
        pool_lock = threading.Lock()

        def take_key() -> int | None:
            with pool_lock:
                return available.pop(0) if available else None

        def work(j: int, cases: pd.DataFrame) -> str:
            tried = []
            while True:
                k = take_key()
                if k is None:
                    return (f"  shard {j+1}: no key left with allowance "
                            f"(tried {tried})")
                tried.append(k)
                try:
                    run_shard(j + 1, cases, os.environ[f"GROQ_API_KEY_{k}"],
                              cfg, model_cfg, meta, args.seed)
                    return f"  shard {j+1}: finished on key {k}"
                except KeyInvalid:
                    # Permanently dead, not merely spent. Without this branch
                    # every case handed to an expired key is written as a
                    # failed row.
                    log(f"  shard {j+1}: key {k} REJECTED (401, invalid or "
                        f"expired), taking another")
                    remaining = outstanding(
                        shards[j], completed(exp_out, args.seed))
                    if not remaining:
                        return f"  shard {j+1}: completed"
                    cases = shards[j][shards[j].case_id.isin(remaining)]
                except QuotaExhausted:
                    log(f"  shard {j+1}: key {k} spent, taking another")
                    # Recompute what is left: the spent key may still have
                    # landed some cases before hitting the limit.
                    remaining = outstanding(
                        shards[j], completed(exp_out, args.seed))
                    if not remaining:
                        return f"  shard {j+1}: completed as key {k} ran out"
                    cases = shards[j][shards[j].case_id.isin(remaining)]
                except Exception as exc:                        # noqa: BLE001
                    return f"  shard {j+1}: {type(exc).__name__}: {exc}"

        todo_shards = sorted(todo)
        with ThreadPoolExecutor(max_workers=min(len(todo_shards),
                                                len(keys))) as ex:
            futs = [ex.submit(work, j,
                              shards[j][shards[j].case_id.isin(todo[j])])
                    for j in todo_shards]
            for fut in as_completed(futs):
                log(fut.result())

        after = len(completed(exp_out, args.seed))
        if after == before and rnd < args.rounds:
            print(f"    round {rnd} completed no cases -- every key in this "
                  f"lane is spent; waiting {args.wait_s}s for the rolling "
                  f"window to release capacity")
            time.sleep(args.wait_s)

    print(f"\nstopped after {args.rounds} rounds; rerun to continue")


if __name__ == "__main__":
    main()
