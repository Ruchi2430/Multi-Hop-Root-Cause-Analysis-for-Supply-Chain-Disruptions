"""Near-tie boundary is a frozen threshold [D-006]."""
from src.retrieval.traverse import Path_, is_near_tie


def _p(w):
    """A candidate path with score `w`.

    `is_near_tie` reads `.score`, so a bare tuple no longer stands in for a
    path: the test must build the type the function is documented against.
    """
    return Path_(nodes=["Root", "ExtendedStockout"], edges=["e_000"],
                 score=w, root="Root")


def test_clear_winner_is_not_a_tie():
    assert not is_near_tie([_p(0.90), _p(0.40)])


def test_close_pair_is_a_tie():
    assert is_near_tie([_p(0.81), _p(0.77)])


def test_boundary_exactly_at_gap_is_not_a_tie():
    assert not is_near_tie([_p(0.80), _p(0.70)])


def test_single_path_is_not_a_tie():
    assert not is_near_tie([_p(0.9)])
