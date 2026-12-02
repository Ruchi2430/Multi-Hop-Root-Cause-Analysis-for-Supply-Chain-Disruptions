"""Runtime leakage guards.

D-005 is a frozen decision, not a guideline. These raise rather than warn,
because a written rule gets broken at 11pm in week 7.
"""
import pandas as pd


class LeakageError(AssertionError):
    """Raised when information from the test set reaches a fitting step."""


def assert_fit_mask_valid(df: pd.DataFrame, fit_mask, mode: str = "main") -> None:
    if fit_mask is None:
        raise LeakageError("fit_mask is required - no full-input default [D-005]")
    if len(fit_mask) != len(df):
        raise LeakageError(f"fit_mask length {len(fit_mask)} != df {len(df)}")
    if bool(fit_mask.all()) and mode != "spatial":
        raise LeakageError(f"fit_mask covers ALL rows in mode={mode} [D-005]")


def assert_no_test_in_fit(df, fit_mask, test_ids) -> None:
    leaked = set(df.loc[fit_mask, "case_id"]) & set(test_ids)
    if leaked:
        raise LeakageError(f"{len(leaked)} test cases inside fit set: "
                           f"{sorted(leaked)[:5]}")


def assert_temporal_split(df, fit_mask, train_end) -> None:
    if (df.loc[fit_mask, "dt"] > pd.Timestamp(train_end)).any():
        raise LeakageError(f"fit set contains dates after {train_end}")


def assert_graph_excludes(graph, test_ids) -> None:
    used = {c for e in graph.edges for c in e.attributes.get("case_ids", [])}
    leaked = used & set(test_ids)
    if leaked:
        raise LeakageError(f"graph built using {len(leaked)} test cases")


def assert_gold_unchanged(path, expected_sha16: str = "bfeb38a57954b3db") -> None:
    import hashlib, pathlib
    got = hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()[:16]
    if got != expected_sha16:
        raise LeakageError(f"gold set changed: {got} != {expected_sha16}")
