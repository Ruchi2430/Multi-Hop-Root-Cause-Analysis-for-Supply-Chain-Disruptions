"""Typed config loading with hashing for provenance."""
import hashlib
from pathlib import Path

import yaml

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


def load(name: str) -> dict:
    """Load config/<name>.yaml. `name` may include a subdirectory."""
    return yaml.safe_load((CONFIG_DIR / f"{name}.yaml").read_text(encoding="utf-8"))


def config_hash(*names: str) -> str:
    """Stable hash of the given configs - stamped into every result row."""
    blob = "".join((CONFIG_DIR / f"{n}.yaml").read_text(encoding="utf-8")
                   for n in sorted(names))
    return hashlib.sha256(blob.encode()).hexdigest()[:12]


# Keys in model.yaml that cannot change a model output: they govern how the
# run is scheduled against the provider, not what the provider returns.
INFRA_KEYS = ("rate_limits", "retry", "pricing_per_1m_tokens")


def science_config_hash() -> str:
    """Hash of every setting that can change a result, and nothing else.

    Two properties matter for provenance, and hashing raw file text gives
    neither. First, an operational fix -- a corrected rate-limit figure, a
    longer retry wait -- must not invalidate the stamp on results it could not
    have affected. Second, editing a comment must not change the stamp either.
    So model.yaml enters with the infrastructure keys dropped, and every file
    enters as normalised YAML rather than as the bytes on disk.
    """
    parts = [yaml.safe_dump(load(n), sort_keys=True)
             for n in ("ontology", "thresholds")]
    model = {k: v for k, v in load("model").items() if k not in INFRA_KEYS}
    parts.append(yaml.safe_dump(model, sort_keys=True))
    return hashlib.sha256("".join(parts).encode()).hexdigest()[:12]

# Config keys that an experiment may declare and that some code path actually
# reads. Anything else in an experiment config is either a typo or an ablation
# whose implementation does not exist yet.
CONSUMED_KEYS = {
    # identity and bookkeeping, read by the runners
    "experiment_id", "name", "test_set", "method", "seeds", "notes",
    "model_profile", "use_llm", "use_graph",
    # retrieval, read by traverse.retrieve_paths
    "max_hops", "beam_width", "min_edge_weight", "fanout_cap",
    # selection and reporting, read by the pipelines and metrics
    "abstention", "near_tie_gap", "uniform_weights", "lift_binning",
    "temporal_filter", "ontology_filter", "fit_mode",
    # hold-out splits declared by the transfer conditions
    "holdout_cities", "train_end",
    # marks a registered design that is deliberately not runnable
    "out_of_scope", "layer", "n_cases",
}

# Declared in configs but read by NOTHING. Running an experiment that relies on
# one of these would succeed and silently produce the unablated result -- the
# ablation would simply not happen, and "removing this component changes
# nothing" would be reported as a finding. Refuse instead.
UNIMPLEMENTED_KEYS: dict[str, str] = {
    # Empty: every flag any config declares is now read by some code path.
    # Add an entry here the moment a config gains a flag nothing consumes.
}


def assert_config_consumed(exp_id: str, cfg: dict) -> None:
    """Refuse a config whose declared behaviour no code implements.

    A silently ignored flag is worse than a crash: the run completes, the
    numbers look plausible, and they are the numbers of the condition the flag
    was supposed to change.
    """
    if cfg.get("out_of_scope"):
        raise NotImplementedError(
            f"{exp_id} is marked out_of_scope in its config and is not "
            f"runnable. See the comment at the top of "
            f"config/experiments/{exp_id}.yaml for why, and "
            f"docs/DECISION_LOG.md D-017.")

    for key, why in UNIMPLEMENTED_KEYS.items():
        if key not in cfg:
            continue
        # Present but set to the value that means "behave normally" is fine.
        if key in ("temporal_filter", "ontology_filter") and cfg[key] is True:
            continue
        if key == "fit_mode" and cfg[key] in (None, "main"):
            continue
        raise NotImplementedError(
            f"{exp_id} sets {key}={cfg[key]!r}, but nothing reads it: {why}. "
            f"Running this would produce the unablated result and report it as "
            f"the ablation.")

    unknown = set(cfg) - CONSUMED_KEYS - set(UNIMPLEMENTED_KEYS)
    if unknown:
        raise ValueError(
            f"{exp_id} declares unrecognised keys {sorted(unknown)}. Add them "
            f"to CONSUMED_KEYS once something reads them, or remove them.")

def apply_model_profile(cfg: dict, model_cfg: dict) -> dict:
    """Overlay a named profile from model.yaml onto the model config (ABL-08).

    Shared by every runner. It lived only in run.py, which meant an experiment
    launched through the sharded runner silently used the default model and the
    capability comparison would have reported the wrong one.
    """
    name = cfg.get("model_profile")
    if not name:
        return model_cfg
    prof = model_cfg.get(name)
    if not prof:
        raise KeyError(f"model_profile '{name}' not in model.yaml")
    merged = {**model_cfg, **prof}
    print(f"  model profile '{name}' -> {merged['model']}")
    return merged
