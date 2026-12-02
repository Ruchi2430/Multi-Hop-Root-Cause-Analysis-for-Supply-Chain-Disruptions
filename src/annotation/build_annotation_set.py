"""Build the human annotation set that breaks the derived-label circularity.

Why this exists
---------------
Every result in the study is currently scored against labels produced by a
deterministic rule over six quantities. Task A therefore measures how well a
method reconstructs that rule, which is not neutral between the conditions
being compared: EXP-04, fitted on the rule's quantities at the rule's own
thresholds, scores 100% by arithmetic, and EXP-03, the same estimator with
learned boundaries, scores 91%.

No amount of further modelling resolves this. It is resolved by obtaining
labels the rule did not generate, and asking whether the ranking survives.

Design
------
**Stratified by derived label, not by stratum.** The question is whether the
per-class picture changes, so every class needs enough cases to see movement.
`FEEDBACK_LOOP` is a sampling stratum rather than a label and is not used here.

**Drawn only from the 100 cases the conditions were evaluated on.** Annotating
cases no method has answered would produce a set that cannot be compared
against anything already measured.

**The annotator sees exactly what EXP-01 saw.** Raw hourly record, the store's
own typical figures, weather and promotion flags -- and none of the derived
quantities (`rate_z`, `precpt_z`, `oos_freq_7d`, `derived_label`, `stratum`,
`hops`). Showing a derived quantity would import the rule into the annotation
and defeat the purpose. This is enforced by an assertion, not by care.

**Blind to every prediction.** The sheet carries no model output and no derived
label, so agreement cannot be anchored by seeing an answer first.

Output
------
`annotation_set.csv`   one row per case, columns for two annotators
`annotation_cases/`    one plain-text evidence file per case
`annotation_key.parquet`  the derived labels, kept separate and NOT given to
                          annotators, for scoring agreement afterwards

Usage:
    python -m src.annotation.build_annotation_set --n 50
    python -m src.annotation.build_annotation_set --n 10 --pilot
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.reasoning import render

ROOT = Path(__file__).resolve().parents[2]
GOLD = ROOT / "data" / "processed" / "gold_200.parquet"
OUT = ROOT / "data" / "annotation"

# Never shown to an annotator: these are the rule's own inputs or its output.
FORBIDDEN = ["rate_z", "precpt_z", "oos_freq_7d", "prev_rate_z", "is_disruption",
             "is_feedback", "derived_label", "stratum", "hops", "own_p90_oos",
             "own_mean_rate", "task", "in_holdout_month"]

LABELS = ["REPLENISHMENT_FAILURE", "LATE_REPLENISHMENT", "CHRONIC_UNDERSTOCK",
          "DEMAND_SURGE_WEATHER", "DEMAND_SURGE_PROMO",
          "DEMAND_SURGE_UNEXPLAINED", "AMBIGUOUS"]


def sample(gold: pd.DataFrame, n: int, seed: int = 20260929) -> pd.DataFrame:
    """Proportional stratified draw over derived_label, within the evaluated 100."""
    pool = gold.sort_values("annotation_order").head(100)
    counts = pool.derived_label.value_counts()
    # Largest-remainder allocation so the totals sum to exactly n.
    exact = counts / counts.sum() * n
    take = exact.astype(int)
    while take.sum() < n:
        take[(exact - take).idxmax()] += 1
        exact[(exact - take).idxmax()] = -1        # do not pick it twice
    picked = pd.concat([
        pool[pool.derived_label == lab].sample(k, random_state=seed)
        for lab, k in take.items() if k > 0])
    return picked.sort_values("annotation_order").reset_index(drop=True)


def evidence_text(case) -> str:
    """The same rendering EXP-01 was given: raw record, nothing derived."""
    body = render.raw_evidence(case)
    low = body.lower()
    for f in FORBIDDEN:
        # A derived field name appearing in the annotator's evidence would
        # import the labelling rule into the annotation.
        assert f.lower() not in low, f"derived field '{f}' leaked into evidence"
    return body


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--pilot", action="store_true",
                    help="D-009 requires a 10-case pilot before full annotation")
    args = ap.parse_args()
    n = 10 if args.pilot else args.n

    gold = pd.read_parquet(GOLD)
    picked = sample(gold, n)

    OUT.mkdir(parents=True, exist_ok=True)
    cases_dir = OUT / ("pilot_cases" if args.pilot else "annotation_cases")
    cases_dir.mkdir(exist_ok=True)

    for case in picked.itertuples():
        (cases_dir / f"{case.case_id}.txt").write_text(
            evidence_text(case), encoding="utf-8")

    sheet = pd.DataFrame({
        "case_id": picked.case_id,
        "evidence_file": [f"{c}.txt" for c in picked.case_id],
        "annotator_1_label": "",
        "annotator_1_confidence": "",
        "annotator_1_chain": "",
        "annotator_2_label": "",
        "annotator_2_confidence": "",
        "annotator_2_chain": "",
        "adjudicated_label": "",
        "notes": "",
    })
    name = "pilot_set" if args.pilot else "annotation_set"
    sheet.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8")

    # The answer key is written separately and must not be opened until both
    # annotators have finished, or the agreement figure is worthless.
    picked[["case_id", "derived_label", "stratum", "hops"]].to_parquet(
        OUT / f"{name}_key.parquet", index=False)

    print(f"{n} cases -> {OUT.relative_to(ROOT)}")
    print(f"  {name}.csv              blank sheet for both annotators")
    print(f"  {cases_dir.name}/       one evidence file per case")
    print(f"  {name}_key.parquet      derived labels, DO NOT OPEN until done")
    print(f"\nclass balance of the draw:")
    key = picked.derived_label.value_counts()
    for lab, k in key.items():
        print(f"  {lab:<26} {k}")
    print(f"\npermitted labels: {', '.join(LABELS)}")


if __name__ == "__main__":
    main()
