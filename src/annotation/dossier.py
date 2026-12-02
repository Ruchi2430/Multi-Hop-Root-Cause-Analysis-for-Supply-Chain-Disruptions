"""Annotation dossier generation.

Blind annotation is only blind if enforced mechanically.
"""

FORBIDDEN = {
    "derived_label", "stratum", "root_cause", "hops", "task",
    "is_feedback", "is_disruption", "rate_z", "precpt_z",
    "oos_freq_7d", "prev_rate_z", "in_holdout_month",
}


def build_dossier(case, history, peers) -> dict:
    """One page of raw evidence. NO labels, NO model output, NO z-scores."""
    raise NotImplementedError("TODO: implement per CODING_GUIDE.md section 12")


def assert_no_leakage(dossier: dict) -> None:
    leaked = FORBIDDEN & set(dossier)
    if leaked:
        raise AssertionError(f"dossier leaks derived fields: {sorted(leaked)}")
