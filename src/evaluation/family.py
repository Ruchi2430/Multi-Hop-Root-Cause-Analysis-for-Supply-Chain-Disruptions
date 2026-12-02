"""Family-wise correction across every comparison the study reports.

`compare.py` corrects across the three seeds of ONE comparison. That is the
right correction for that question and the wrong one for the study: roughly
forty tests are reported in total, and at alpha = 0.05 about two would reach
significance by chance alone. A reader has no way to tell which.

The remedy is not to correct everything together -- that would be absurdly
conservative and would punish the pre-registered comparisons for the
exploratory ones. It is to **declare the families in advance of the correction**
and correct within each:

  **CONFIRMATORY** -- the comparisons the experimental design registered before
  any model was run. These carry the thesis's claims, and Holm-Bonferroni is
  applied across the whole family, not just across seeds.

  **EXPLORATORY** -- ablations and analyses that arose from the results. They
  are hypothesis-generating. They are reported with uncorrected p-values and
  labelled as exploratory; no claim rests on them.

Which family a comparison belongs to is fixed here in code, so it cannot be
decided after seeing which way a p-value fell.

Usage:
    python -m src.evaluation.family
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.evaluation.compare import correctness, mcnemar_exact, min_detectable_effect

ROOT = Path(__file__).resolve().parents[2]
METRICS = ROOT / "results" / "metrics"

SEEDED = {"exp_01", "exp_02", "exp_06", "abl_01", "abl_02", "abl_03",
          "abl_06", "abl_07"}

# Registered in docs/EXPERIMENTAL_DESIGN.md before any model was run: the
# comparison programme is "does each added component beat the one below it".
CONFIRMATORY = [
    ("exp_00", "exp_01", "does a language model beat the floor"),
    ("exp_01", "exp_02", "does retrieval beat unstructured reasoning"),
    ("exp_02", "exp_06", "does causal structure beat similarity retrieval"),
    ("exp_05", "exp_06", "does generative selection beat max-weight traversal"),
    ("exp_03", "exp_06", "does the framework beat the statistical baseline"),
]

# Everything that came out of the results rather than the design.
EXPLORATORY = [
    ("exp_06", "abl_01", "max_hops = 1"),
    ("exp_06", "abl_02", "max_hops = 2"),
    ("exp_06", "abl_03", "max_hops = 3"),
    ("exp_06", "abl_06", "uniform edge weights"),
    ("exp_06", "abl_07", "abstention disabled"),
    ("exp_01", "exp_06", "framework vs unstructured (not a registered step)"),
    ("exp_02", "exp_03", "statistics vs retrieval (not a registered step)"),
]


def run_pair(a: str, b: str, seeds=(42, 43, 44)) -> dict:
    ds, ps, disc = [], [], []
    for s in seeds:
        ca = correctness(a, s if a in SEEDED else 42)
        cb = correctness(b, s if b in SEEDED else 42)
        m = mcnemar_exact(ca, cb)
        ds.append(100 * (m["acc_b"] - m["acc_a"]))
        ps.append(m["p_value"])
        disc.append(m["discordant"])
    # Three ways to reduce three seeds to one p-value, reported together,
    # because the choice is not neutral and picking one after seeing the
    # results is precisely the freedom this module exists to remove.
    #
    #   worst   least favourable seed. Conservative, and the right default
    #           here because the seeds share cases and are NOT independent.
    #   median  the middle seed.
    #   Fisher  the standard combination of INDEPENDENT p-values; listed for
    #           completeness and anti-conservative in this design.
    from scipy import stats as _st
    chi = -2 * float(np.sum(np.log(np.clip(ps, 1e-300, 1))))
    return {"a": a, "b": b, "mean_delta": float(np.mean(ds)),
            "p_per_seed": ps,
            "p_worst": float(max(ps)),
            "p_median": float(np.median(ps)),
            "p_fisher": float(_st.chi2.sf(chi, 2 * len(ps))),
            "median_discordant": int(np.median(disc))}


def holm(ps: list[float]) -> list[float]:
    order = np.argsort(ps)
    k = len(ps)
    adj = [0.0] * k
    running = 0.0
    for rank, i in enumerate(order):
        val = min(1.0, (k - rank) * ps[i])
        running = max(running, val)        # Holm is monotone non-decreasing
        adj[i] = running
    return adj


def main() -> None:
    alpha = 0.05
    out = {}

    for fam_name, fam in (("CONFIRMATORY", CONFIRMATORY),
                          ("EXPLORATORY", EXPLORATORY)):
        rows = [dict(run_pair(a, b), question=q) for a, b, q in fam]
        schemes = {}
        for scheme in ("p_worst", "p_median", "p_fisher"):
            raw = [r[scheme] for r in rows]
            schemes[scheme] = holm(raw) if fam_name == "CONFIRMATORY" else raw
        for i, r in enumerate(rows):
            r["adjusted"] = {k: float(v[i]) for k, v in schemes.items()}
            votes = [v[i] < alpha for v in schemes.values()]
            r["significant"] = all(votes)
            r["disputed"] = any(votes) and not all(votes)
            r["n_schemes_significant"] = int(sum(votes))

        print(f"\n{'=' * 90}")
        print(f"{fam_name} family -- {len(rows)} comparisons, "
              f"{'Holm-Bonferroni across the family' if fam_name == 'CONFIRMATORY' else 'UNCORRECTED, hypothesis-generating only'}")
        print(f"{'=' * 90}\n")
        print(f"  {'comparison':<24}{'delta':>8}{'worst':>10}{'median':>10}"
              f"{'Fisher':>11}{'verdict':>18}")
        print("  " + "-" * 86)
        for r in rows:
            a_, n = r["adjusted"], r["n_schemes_significant"]
            v = ("significant" if n == 3 else
                 f"DISPUTED ({n}/3)" if n else "not significant")
            print(f"  {r['b'] + ' vs ' + r['a']:<24}{r['mean_delta']:>+8.2f}"
                  f"{a_['p_worst']:>10.4f}{a_['p_median']:>10.4f}"
                  f"{a_['p_fisher']:>11.3g}{v:>18}")
        for r in [x for x in rows if x["disputed"]]:
            print(f"    NOTE {r['b']} vs {r['a']}: significant under "
                  f"{r['n_schemes_significant']} of 3 seed-combination schemes. "
                  f"The verdict depends on the")
            print(f"         combination rule, so it must NOT be reported as a "
                  f"clean null -- treat the effect as real and the exact p as "
                  f"unresolved at n=100.")
        for r in rows:
            if not r["significant"]:
                mde = min_detectable_effect(r["median_discordant"], alpha)
                if mde.get("mde_pp") == mde.get("mde_pp"):
                    print(f"    {r['b']} vs {r['a']}: null, but the median "
                          f"{mde['n_discordant']} discordant pairs could only "
                          f"detect {mde['mde_pp']:.0f} pp of that set")
        out[fam_name] = rows

    print(f"\n{'=' * 90}\nHOW TO READ THIS\n{'=' * 90}")
    n_conf = len(CONFIRMATORY)
    n_expl = len(EXPLORATORY)
    print(f"  {n_conf} confirmatory comparisons, Holm-corrected as one family.")
    print(f"  {n_expl} exploratory comparisons, uncorrected: they generate "
          f"hypotheses, they do not test them.")
    print(f"  Family membership is fixed in src/evaluation/family.py and was "
          f"not chosen after seeing the p-values.")
    sig = [r for r in out['CONFIRMATORY'] if r['significant']]
    dis = [r for r in out['CONFIRMATORY'] if r['disputed']]
    if dis:
        print(f"  Disputed (scheme-dependent, NOT nulls): " +
              ", ".join(r['b'] + ' vs ' + r['a'] for r in dis))
    print(f"\n  Confirmatory results surviving correction: "
          f"{len(sig)} of {n_conf}")
    for r in sig:
        print(f"    {r['b']} vs {r['a']:<10} {r['mean_delta']:+.2f} pp   "
              f"{r['question']}")

    METRICS.mkdir(parents=True, exist_ok=True)
    (METRICS / "family_corrected.json").write_text(
        json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(f"\nwritten to results/metrics/family_corrected.json")


if __name__ == "__main__":
    main()
