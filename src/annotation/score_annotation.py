"""Score the annotation study: agreement, and whether the ranking survives.

Two questions, in order.

**1. Are the human labels usable at all?**
Cohen's kappa between the two annotators. D-009 requires a 10-case pilot first:
if agreement is poor the instrument is revised before the full set is annotated,
because a noisy reference set cannot adjudicate anything.

**2. Does the derived-label ranking survive human labels?**
This is the question the whole study needs answered. Every condition is
re-scored against the adjudicated human labels on the same cases, and the
comparison that matters is EXP-03 against EXP-06. On rule-derived labels EXP-03
leads by 12 points, which is the expected behaviour of a model fitted on the
rule's own feature family. If that lead shrinks or reverses under labels the
rule did not generate, the gap was an artefact of the labelling procedure. If it
holds, it is a real deficit and must be reported as one.

The script does not decide which of those happened. It reports both numbers.

Usage:
    python -m src.annotation.score_annotation --pilot      # agreement only
    python -m src.annotation.score_annotation              # full study
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
from scipy import stats

from src.runner.score import merge

ROOT = Path(__file__).resolve().parents[2]
ANN = ROOT / "data" / "annotation"

CONDITIONS = ["exp_00", "exp_01", "exp_02", "exp_03", "exp_05", "exp_06"]
SEEDED = {"exp_01", "exp_02", "exp_06"}


def cohen_kappa(a: pd.Series, b: pd.Series) -> float:
    labels = sorted(set(a) | set(b))
    idx = {l: i for i, l in enumerate(labels)}
    n = len(a)
    obs = sum(x == y for x, y in zip(a, b)) / n
    pa = pd.Series(a).value_counts(normalize=True)
    pb = pd.Series(b).value_counts(normalize=True)
    exp = sum(pa.get(l, 0) * pb.get(l, 0) for l in labels)
    return (obs - exp) / (1 - exp) if exp < 1 else 1.0


def interpret(k: float) -> str:
    for thresh, word in ((0.80, "almost perfect"), (0.60, "substantial"),
                         (0.40, "moderate"), (0.20, "fair")):
        if k >= thresh:
            return word
    return "poor -- revise the instrument before annotating the full set"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true")
    args = ap.parse_args()
    name = "pilot_set" if args.pilot else "annotation_set"

    sheet = pd.read_csv(ANN / f"{name}.csv")
    done = sheet[sheet.annotator_1_label.notna()
                 & sheet.annotator_2_label.notna()]
    if done.empty:
        raise SystemExit(
            f"{name}.csv has no completed rows yet. Both annotators fill in "
            f"annotator_1_label and annotator_2_label, then rerun this.")

    # ---- 1. agreement -------------------------------------------------
    a1, a2 = done.annotator_1_label, done.annotator_2_label
    k = cohen_kappa(a1, a2)
    raw = float((a1.values == a2.values).mean())
    print(f"\n{'='*66}\nINTER-ANNOTATOR AGREEMENT  (n = {len(done)})\n{'='*66}")
    print(f"  raw agreement   {100*raw:.1f}%")
    print(f"  Cohen's kappa   {k:.3f}   ({interpret(k)})")

    disagree = done[a1.values != a2.values]
    if len(disagree):
        print(f"\n  {len(disagree)} disagreements:")
        for r in disagree.itertuples():
            print(f"    {r.case_id:<22} {r.annotator_1_label} | {r.annotator_2_label}")

    if args.pilot:
        print("\nPilot only. If kappa is below 0.60, revise the instrument "
              "before annotating the full set (D-009).")
        return

    # ---- 2. does the ranking survive? ---------------------------------
    if "adjudicated_label" not in done or done.adjudicated_label.isna().all():
        raise SystemExit(
            "\nAgreement computed, but `adjudicated_label` is empty. Resolve "
            "the disagreements above and fill that column before the ranking "
            "can be re-scored.")

    human = done.set_index("case_id").adjudicated_label
    key = pd.read_parquet(ANN / f"{name}_key.parquet").set_index("case_id")
    derived = key.derived_label.reindex(human.index)

    print(f"\n{'='*66}\nHUMAN vs DERIVED LABELS  (n = {len(human)})\n{'='*66}")
    agree = float((human.values == derived.values).mean())
    print(f"  the rule agrees with human judgement on {100*agree:.1f}% of cases")
    print(f"  -> this is the ceiling any method can reach on derived labels")

    print(f"\n{'='*66}\nDOES THE RANKING SURVIVE?  (same {len(human)} cases)\n{'='*66}")
    print(f"  {'condition':<12}{'vs derived':>12}{'vs human':>11}{'shift':>9}")
    out = {}
    for exp in CONDITIONS:
        accs_d, accs_h = [], []
        seeds = (42, 43, 44) if exp in SEEDED else (42,)
        for s in seeds:
            try:
                d = merge(exp, s).set_index("case_id")
            except SystemExit:
                continue
            pred = d.pred_label.reindex(human.index)
            accs_d.append(float((pred.values == derived.values).mean()))
            accs_h.append(float((pred.values == human.values).mean()))
        if not accs_d:
            continue
        md, mh = 100 * sum(accs_d) / len(accs_d), 100 * sum(accs_h) / len(accs_h)
        out[exp] = (md, mh)
        print(f"  {exp:<12}{md:>11.2f}%{mh:>10.2f}%{mh-md:>+9.2f}")

    if "exp_03" in out and "exp_06" in out:
        gd = out["exp_06"][0] - out["exp_03"][0]
        gh = out["exp_06"][1] - out["exp_03"][1]
        print(f"\n  EXP-06 minus EXP-03")
        print(f"    on derived labels   {gd:+.2f} pp")
        print(f"    on human labels     {gh:+.2f} pp")
        print(f"    change              {gh-gd:+.2f} pp")
        if gh > gd:
            print("\n  The gap narrowed under human labels: part of EXP-03's "
                  "advantage\n  was recovery of the labelling rule rather than "
                  "causal attribution.")
        else:
            print("\n  The gap did not narrow. EXP-03's advantage is not an "
                  "artefact of\n  the labelling procedure, and must be reported "
                  "as a real deficit.")
        n = len(human)
        print(f"\n  n = {n}. Treat this as indicative unless n is large enough "
              f"for the\n  paired test to detect the gap; run "
              f"src.evaluation.compare on the\n  re-scored labels to state "
              f"significance rather than inferring it.")


if __name__ == "__main__":
    main()
