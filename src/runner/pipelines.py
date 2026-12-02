"""One pipeline per experimental condition.

Implemented here are the three conditions that require no causal graph:

  EXP-00  majority class      deterministic, no model
  EXP-01  unstructured model  raw records, no retrieval
  EXP-02  similarity retrieval embeddings over a held-out pool

Each returns a dict conforming to the result schema in CODING_GUIDE section 27.
"""
from __future__ import annotations

import time
import hashlib
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from src.evaluation.metrics import CHAIN_NODES, CLASSES, FEEDBACK_CHAIN
from src.graph.lift import ROOT_NODE, LiftModel
from src.graph.nodes import ROOT_TO_LABEL, NodeActivator
from src.retrieval.traverse import GRAPH_PATH, CausalGraph, is_near_tie, retrieve_paths
from src.reasoning import prompts, render
from src.reasoning.client import LLMClient

ROOT = Path(__file__).resolve().parents[2]
POOL_PATH = ROOT / "data" / "processed" / "retrieval_pool.parquet"


def _blank(case) -> dict:
    return {
        "case_id": case.case_id,
        "store_id": int(case.store_id), "product_id": int(case.product_id),
        "city_id": int(case.city_id), "dt": case.dt,
        "true_label": case.derived_label, "true_hops": int(case.hops),
        "task": case.task, "stratum": case.stratum,
        "in_holdout_month": bool(case.in_holdout_month),
        "gold_chain": (FEEDBACK_CHAIN if case.stratum == "FEEDBACK_LOOP"
                       else CHAIN_NODES[case.derived_label]),
        "pred_label": None, "pred_ranked": [], "pred_chain": [],
        "pred_verdict": None, "pred_confidence": np.nan, "narrative": None,
        "near_tie": False,
        "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0,
        "latency_s": 0.0, "attempts": 0, "error": None,
    }


# ---------------------------------------------------------------- EXP-00
def _training_majority(pool: pd.DataFrame) -> str:
    return pool.derived_label.value_counts().idxmax()


def exp00_majority(case, cfg, seed, ctx) -> dict:
    """Always predict the most common class IN THE TRAINING POOL.

    Predicting the most common class of the *evaluation* set would use test
    labels, so the honest baseline uses the training distribution. The best
    achievable constant prediction is reported separately as a reference line.
    """
    t0 = time.time()
    r = _blank(case)
    label = ctx["majority_label"]
    r.update({
        "pred_label": label,
        "pred_ranked": ctx["ranked_labels"][:3],
        "pred_chain": CHAIN_NODES[label],
        "pred_verdict": "diagnosis",
        "pred_confidence": ctx["majority_share"],
        "narrative": f"Constant prediction: {label}.",
        "latency_s": time.time() - t0,
    })
    return r


# ---------------------------------------------------------------- EXP-01
def _apply_llm(r: dict, res, cfg) -> dict:
    r.update({"prompt_tokens": res.prompt_tokens,
              "completion_tokens": res.completion_tokens,
              "total_tokens": res.total_tokens,
              "latency_s": res.latency_s, "attempts": res.attempts})
    if not res.ok:
        r["error"] = res.error
        return r

    d = res.data
    verdict = str(d.get("verdict", "diagnosis"))
    ranked = [str(x) for x in (d.get("ranked_causes") or []) if x]
    label = str(d.get("root_cause") or (ranked[0] if ranked else "")) or None

    # A label outside the permitted set is a prediction error, not a crash.
    if label is not None and label not in CLASSES:
        r["error"] = f"label outside vocabulary: {label}"

    r.update({
        "pred_label": label,
        "pred_ranked": ranked or ([label] if label else []),
        "pred_chain": [str(n) for n in (d.get("chain") or [])],
        "pred_verdict": verdict,
        "pred_confidence": float(d["confidence"]) if isinstance(
            d.get("confidence"), (int, float)) else np.nan,
        "narrative": str(d.get("narrative") or "")[:1200],
    })
    if not cfg.get("abstention", True) and verdict == "insufficient_evidence":
        r["pred_verdict"] = "diagnosis"
    return r


def exp01_flat_llm(case, cfg, seed, ctx) -> dict:
    """No graph, no retrieval. Raw operational record only."""
    r = _blank(case)
    res = ctx["llm"].complete(prompts.SYSTEM,
                              prompts.exp01_user(render.raw_evidence(case)),
                              seed=seed)
    return _apply_llm(r, res, cfg)


# ---------------------------------------------------------------- EXP-02
@lru_cache(maxsize=1)
def _load_index(model_name: str, top_k: int):
    """Embed the retrieval pool once and cache it for the whole run.

    Similarity is a plain dot product over 20,000 normalised 384-dimensional
    vectors, which takes microseconds. No approximate index is needed, and
    avoiding faiss also avoids a second OpenMP runtime.
    """
    import os
    # Anaconda on Windows links OpenMP twice (MKL and torch). Without this the
    # import aborts. Set before torch is imported or it has no effect.
    os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
    # transformers probes for a TensorFlow backend on import. The TF install
    # on this machine has a broken native DLL, and the probe surfaces that as
    # an import failure even though only the torch backend is used.
    os.environ["USE_TF"] = "0"
    os.environ["TRANSFORMERS_NO_TF"] = "1"
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
    from sentence_transformers import SentenceTransformer

    if not POOL_PATH.exists():
        raise RuntimeError(
            "retrieval pool missing. Run: python -m src.labeling.build_retrieval_pool")
    pool = pd.read_parquet(POOL_PATH)
    sigs = [render.case_signature(row) for row in pool.itertuples()]
    model = SentenceTransformer(model_name)

    # Embedding 20,000 signatures takes about four and a half minutes, and the
    # lru_cache above only survives within one process. Under a fragmented
    # token allowance a run is resumed many times, so that cost is paid over
    # and over for a result that cannot change.
    #
    # The cache key is a hash of the model name and the signatures themselves,
    # not of the pool file. That is what makes reuse safe: if the pool changes,
    # or `render.case_signature` changes how a case is written, the signatures
    # change, the key changes, and the cache misses. A stale cache cannot be
    # silently reused.
    key = hashlib.sha256(
        "\n".join([model_name, *sigs]).encode("utf-8")).hexdigest()[:16]
    cache = POOL_PATH.parent / f"embed_cache_{key}.npy"
    if cache.exists():
        emb = np.load(cache)
        if emb.shape[0] == len(sigs):
            print(f"embedding cache hit: {cache.name}")
            return model, pool.reset_index(drop=True), sigs, emb
        # Wrong length means a corrupt or truncated file, not a stale one.
        print(f"embedding cache {cache.name} has {emb.shape[0]} rows, "
              f"expected {len(sigs)} -- recomputing")

    emb = np.asarray(model.encode(sigs, batch_size=256, show_progress_bar=True,
                                  normalize_embeddings=True), np.float32)
    np.save(cache, emb)
    print(f"embedding cache written: {cache.name}")
    return model, pool.reset_index(drop=True), sigs, emb


def exp02_vector_rag(case, cfg, seed, ctx) -> dict:
    """Similarity retrieval over a pool that excludes every gold case."""
    r = _blank(case)
    model, pool, sigs, emb = ctx["index"]
    top_k = ctx["top_k"]

    q = model.encode([render.case_signature(case)], normalize_embeddings=True)
    scores = emb @ np.asarray(q, np.float32).T.ravel()
    idx = np.argsort(-scores)[:top_k]

    neigh = []
    for i in idx:
        row = pool.iloc[int(i)]
        chain = (FEEDBACK_CHAIN if row.stratum == "FEEDBACK_LOOP"
                 else CHAIN_NODES[row.derived_label])
        neigh.append({"score": float(scores[i]), "signature": sigs[int(i)],
                      "label": row.derived_label, "chain": chain})

    res = ctx["llm"].complete(
        prompts.SYSTEM,
        prompts.exp02_user(render.raw_evidence(case), render.neighbour_block(neigh)),
        seed=seed)
    r = _apply_llm(r, res, cfg)
    r["n_candidate_paths"] = len(neigh)
    r["top1_weight"] = neigh[0]["score"] if neigh else np.nan
    r["top2_weight"] = neigh[1]["score"] if len(neigh) > 1 else np.nan
    if len(neigh) > 1:
        r["near_tie"] = abs(neigh[0]["score"] - neigh[1]["score"]) < cfg.get(
            "near_tie_gap", 0.10)
    return r


# ---------------------------------------------------------------- EXP-03
def exp03_statistical(case, cfg, seed, ctx) -> dict:
    """Conditional-lift attribution. No language model, single hop.

    Names the most strongly associated root cause and asserts a direct link
    from it to the symptom. It does not reconstruct intermediate steps, so its
    chain is deliberately two nodes long: this is what a single-hop method
    actually claims.

    Reading its Task B scores requires care. Directional accuracy is trivially
    satisfied by a two-node chain, since the only ordered pair is cause before
    symptom. Hop completeness is the metric that exposes the absence of
    intermediate structure, and it should be read alongside.
    """
    t0 = time.time()
    r = _blank(case)
    model = ctx["lift_model"]
    label, ranked, conf, scores = model.predict(case)

    r.update({
        "pred_label": label,
        "pred_ranked": ranked[:3],
        "pred_chain": [ROOT_NODE[label], "ExtendedStockout"],
        "pred_verdict": "diagnosis",
        "pred_confidence": conf,
        "narrative": (f"Highest conditional lift favours {label} "
                      f"(posterior {conf:.2f})."),
        "top1_weight": conf,
        "top2_weight": scores[ranked[1]],
        "near_tie": abs(conf - scores[ranked[1]]) < cfg.get("near_tie_gap", 0.10),
        "n_candidate_paths": len(CLASSES),
        "latency_s": time.time() - t0,
    })
    return r


# ---------------------------------------------------------------- EXP-05
def exp05_traversal(case, cfg, seed, ctx) -> dict:
    """Graph traversal only. No language model.

    Activates the node types this case's evidence supports, walks backwards
    from the symptom over the weighted causal graph, and returns the highest
    scoring complete path. The root of that path determines the predicted
    cause.

    This isolates what the graph contributes on its own, so that EXP-06 can
    be read as the value added by generative reasoning over the same
    retrieval rather than as the value of the whole pipeline.
    """
    t0 = time.time()
    r = _blank(case)
    graph, activator = ctx["graph"], ctx["activator"]

    active = set(activator.activate(case))
    paths = retrieve_paths(
        graph, active,
        max_hops=cfg.get("max_hops", 5),
        beam=cfg.get("beam_width", 20),
        min_weight=cfg.get("min_edge_weight", 0.1),
        fanout_cap=cfg.get("fanout_cap", 50))

    r["n_candidate_paths"] = len(paths)
    r["latency_s"] = time.time() - t0

    if not paths:
        # No admissible path. Recorded as an abstention rather than a guess,
        # which is the honest outcome for a method with no fallback.
        r.update({"pred_verdict": "insufficient_evidence",
                  "narrative": "No admissible causal path retrieved.",
                  "error": None})
        return r

    best = paths[0]
    label = ROOT_TO_LABEL.get(best.root)

    ranked, seen = [], set()
    for p in paths:
        lb = ROOT_TO_LABEL.get(p.root)
        if lb and lb not in seen:
            seen.add(lb)
            ranked.append(lb)

    total = sum(p.score for p in paths) or 1.0
    r.update({
        "pred_label": label,
        "pred_ranked": ranked[:3],
        "pred_chain": best.nodes,
        "pred_edge_ids": best.edges,
        "pred_verdict": "diagnosis",
        "pred_confidence": best.score / total,
        "narrative": " -> ".join(best.nodes),
        "top1_weight": best.score,
        "top2_weight": paths[1].score if len(paths) > 1 else np.nan,
        "near_tie": is_near_tie(paths, cfg.get("near_tie_gap", 0.10)),
    })
    return r


# ---------------------------------------------------------------- EXP-06
def exp06_proposed(case, cfg, seed, ctx) -> dict:
    """The proposed framework: graph retrieval plus constrained generation.

    Retrieval is byte-identical to EXP-05. The only difference is what selects
    among the candidates: a language model that also sees how strongly each
    condition holds in this case, rather than argmax over edge weight.

    That isolates the contribution of generative reasoning. EXP-05 established
    the ceiling (recall@10 = 0.730) and the specific failure to attack: max
    weight traversal prefers the globally heavier promotion edge over the
    rainfall edge regardless of the actual rainfall.
    """
    r = _blank(case)
    graph, activator = ctx["graph"], ctx["activator"]

    active = activator.activate(case)
    paths = retrieve_paths(
        graph, set(active),
        max_hops=cfg.get("max_hops", 5),
        beam=cfg.get("beam_width", 20),
        min_weight=cfg.get("min_edge_weight", 0.1),
        fanout_cap=cfg.get("fanout_cap", 50))

    r["n_candidate_paths"] = len(paths)

    if not paths:
        if cfg.get("abstention", True):
            r.update({"pred_verdict": "insufficient_evidence",
                      "narrative": "No admissible causal path retrieved."})
            return r
        # ABL-07. Abstention disabled, so the system must answer even where the
        # graph offers it nothing.
        #
        # The `abstention: False` flag alone does not reach these cases: it
        # rewrites a verdict the MODEL chose, and the model is never consulted
        # here -- there is no path to reason about. In EXP-06 every abstention
        # was of this structural kind, so the flag changed nothing and the
        # ablation silently measured the unablated condition.
        #
        # The honest counterfactual is what the system would answer if refusal
        # were not permitted: fall back to unstructured reasoning over the raw
        # record, exactly as EXP-01 does. That measures what abstention gives
        # up, rather than leaving the question untested.
        forced = exp01_flat_llm(case, {**cfg, "use_llm": True}, seed, ctx)
        forced["n_candidate_paths"] = 0
        forced["forced_answer"] = True
        forced["pred_verdict"] = "diagnosis"
        return forced

    # Normalised confidences -- raw score products do not occupy the scale the
    # near-tie threshold was registered against (see EXP-05 report, 8.4).
    total = sum(p.score for p in paths) or 1.0
    norm = [p.score / total for p in paths]
    r["top1_weight"] = norm[0]
    r["top2_weight"] = norm[1] if len(norm) > 1 else np.nan
    r["near_tie"] = (len(norm) > 1
                     and abs(norm[0] - norm[1]) < cfg.get("near_tie_gap", 0.10))
    r["traversal_label"] = ROOT_TO_LABEL.get(paths[0].root)

    res = ctx["llm"].complete(
        prompts.SYSTEM_GRAPH,
        prompts.exp06_user(render.raw_evidence(case),
                           render.active_conditions(active),
                           render.candidate_paths(paths),
                           render.edge_reference(graph, paths)),
        seed=seed)
    r = _apply_llm(r, res, cfg)

    d = res.data if res.ok else {}
    refs = [str(x) for x in (d.get("evidence_refs") or [])]
    r["pred_edge_ids"] = refs
    r["overrode_top_path"] = bool(d.get("overrode_top_path", False))
    r["chosen_path"] = d.get("chosen_path")

    # Grounding is now checkable against real edge identifiers rather than
    # against a node vocabulary.
    if refs:
        r["edge_grounding"] = sum(x in graph.edge_ids for x in refs) / len(refs)
        r["n_bad_edge_refs"] = sum(x not in graph.edge_ids for x in refs)
    else:
        r["edge_grounding"] = (1.0 if r["pred_verdict"] == "insufficient_evidence"
                               else 0.0)
        r["n_bad_edge_refs"] = 0
    return r


# ---------------------------------------------------------------- registry
PIPELINES = {
    "majority": exp00_majority,
    "flat_llm": exp01_flat_llm,
    "vector_rag": exp02_vector_rag,
    "statistical": exp03_statistical,
    "traversal": exp05_traversal,
    "proposed": exp06_proposed,
}


def build_context(cfg: dict, model_cfg: dict) -> dict:
    """Prepare anything shared across all cases in a run."""
    ctx: dict = {}
    method = cfg["method"]

    if method == "majority":
        if not POOL_PATH.exists():
            raise RuntimeError(
                "retrieval pool missing. Run: python -m src.labeling.build_retrieval_pool")
        pool = pd.read_parquet(POOL_PATH)
        counts = pool.derived_label.value_counts()
        ctx["majority_label"] = counts.idxmax()
        ctx["ranked_labels"] = counts.index.tolist()
        ctx["majority_share"] = float(counts.iloc[0] / counts.sum())

    if method == "statistical":
        if not POOL_PATH.exists():
            raise RuntimeError(
                "retrieval pool missing. Run: python -m src.labeling.build_retrieval_pool")
        pool = pd.read_parquet(POOL_PATH)
        # Fitted on the pool, which excludes every evaluation case [D-005].
        mode = cfg.get("lift_binning", "quantile")
        ctx["lift_model"] = LiftModel(mode=mode).fit(pool)
        ctx["lift_pool"] = pool

    if method in {"traversal", "proposed"}:
        corpus_path = POOL_PATH.parent / "graph_corpus.parquet"
        if not corpus_path.exists():
            raise RuntimeError("graph corpus missing. Run: python -m src.graph.corpus")
        # ABL-04 and ABL-05 need a graph BUILT differently, not merely read
        # differently: the temporal and ontology filters act at construction
        # time. Each variant lives in its own file so the ablation cannot
        # silently fall back to the main graph.
        gp = GRAPH_PATH
        fm = cfg.get("fit_mode", "main")
        if not cfg.get("temporal_filter", True):
            gp = gp.with_name("causal_graph_no_temporal.json")
        elif not cfg.get("ontology_filter", True):
            gp = gp.with_name("causal_graph_no_ontology.json")
        elif fm in ("spatial", "temporal"):
            # EXP-07/08: a graph estimated without seeing the held-out cities
            # or period. Using the main graph here would test transfer against
            # structure already learned from the test data.
            gp = gp.with_name(f"causal_graph_{fm}.json")
        if gp != GRAPH_PATH and not gp.exists():
            if gp.name.endswith(("_spatial.json", "_temporal.json")):
                flag = f"--fit-mode {gp.stem.rsplit('_', 1)[1]}"
            else:
                flag = ("--no-temporal-filter" if "no_temporal" in gp.name
                        else "--no-ontology-filter")
            raise RuntimeError(
                f"{gp.name} missing. Build it first:\n"
                f"  python -m src.graph.build {flag} --out {gp}")
        ctx["graph"] = CausalGraph.load(
            gp, uniform_weights=cfg.get("uniform_weights", False))
        # Activation boundaries are fitted on the same corpus the graph was
        # estimated from, never on the evaluation set.
        corpus = pd.read_parquet(corpus_path)
        if fm in ("spatial", "temporal"):
            from src.graph.build import fit_mask
            corpus = corpus[fit_mask(corpus, fm, cfg)]
        ctx["activator"] = NodeActivator().fit(corpus)

    if cfg.get("use_llm"):
        ctx["llm"] = LLMClient(model_cfg)

    if method == "vector_rag":
        e = model_cfg["embedding"]
        ctx["top_k"] = e["top_k"]
        ctx["index"] = _load_index(e["model"], e["top_k"])

    return ctx
