"""Results-chapter figures, black-and-white for print (plan W8).

Design constraints, and why each one is here:

**Grayscale plus texture, not colour.** The thesis is printed monochrome (the
supervisor plan is set without colour formatting), which is the case where hue
cannot carry identity. Texture takes over: hatching at 45 degrees and its 135
degree mirror only, never horizontal or vertical, because those read as
gridlines or as bars. Fills step along one grey ramp so magnitude stays ordered.

**Never two y-axes.** Where a figure must show two measures on different scales
it uses two panels sharing the x-axis. A dual-scale chart invites the reader to
compare two things that are not comparable, and the reversal in F1 is exactly the
claim that would be destroyed by it.

**Emphasis over categorical where one series is the point.** F1, F2 and F6 darken
the conditions the argument is about and leave the rest in a recessive grey,
because a fully categorical palette buries the two bars a reader needs to see.

**Legend whenever more than one series is drawn, and direct labels on the values
that carry the argument** -- never a number on every mark.

Usage:
    python -m src.reporting.figures
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.evaluation.metrics import evaluate
from src.runner.score import merge

ROOT = Path(__file__).resolve().parents[2]
METRICS = ROOT / "results" / "metrics"
OUT = ROOT / "results" / "figures"

# ---- monochrome tokens ----------------------------------------------------
INK        = "#1a1a1a"      # primary text and mark outlines
INK_2      = "#4d4d4d"      # secondary text
MUTED      = "#8c8c8c"      # de-emphasised marks
GRID       = "#d9d9d9"      # recessive grid
RAMP       = ["#f2f2f2", "#d9d9d9", "#bfbfbf", "#a6a6a6",
              "#8c8c8c", "#737373", "#404040"]     # light -> dark
FOCUS      = "#404040"      # the series the argument is about
CONTEXT    = "#d9d9d9"      # everything else
HATCH_A, HATCH_B = "///", "\\\\\\"                  # 45 and 135 only

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 9,
    "axes.edgecolor": INK_2,
    "axes.linewidth": 0.8,
    "axes.labelcolor": INK,
    "axes.titlesize": 10,
    "xtick.color": INK_2, "ytick.color": INK_2,
    "xtick.labelsize": 8, "ytick.labelsize": 8,
    "grid.color": GRID, "grid.linewidth": 0.6,
    "legend.frameon": False, "legend.fontsize": 8,
    "figure.dpi": 200, "savefig.dpi": 300,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})

SEEDED = {"exp_01", "exp_02", "exp_06", "abl_01", "abl_02", "abl_03",
          "abl_06", "abl_07"}


def stat(exp: str) -> dict:
    agg = METRICS / f"{exp}_aggregate.json"
    if agg.exists():
        h = json.load(open(agg, encoding="utf-8"))["headline"]
        d = {k: h[k]["mean"] for k in h}
        d["_sd"] = {k: h[k]["sd"] for k in h}
        return d
    r = evaluate(merge(exp, 42))
    a, b, f = r["task_a"], r["task_b"], r["faithfulness"]
    return {"acc@1": 100 * a["acc@1"], "macro F1": a["macro_f1"],
            "path F1": b["path_f1"], "exact match": 100 * b["exact_match"],
            "hop completeness": b["hop_completeness"],
            "directional": b["directional_accuracy"],
            "ECE": r["calibration"]["ece"], "_sd": {}}


def _tidy(ax, ylabel=None, xlabel=None, title=None, ygrid=True):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    if ygrid:
        ax.set_axisbelow(True)
        ax.yaxis.grid(True)
    if ylabel: ax.set_ylabel(ylabel, color=INK)
    if xlabel: ax.set_xlabel(xlabel, color=INK)
    if title:  ax.set_title(title, color=INK, loc="left", pad=8)


# ------------------------------------------------------------------- F1
def f1_reversal():
    """The central result: rank order on Task A reverses on Task B.

    Two panels, not two y-axes. Accuracy and hop completeness are different
    quantities on different scales; putting them on one twinned axis would
    invite exactly the false comparison the figure exists to prevent.
    """
    conds = [("EXP-00", "exp_00"), ("EXP-01", "exp_01"), ("EXP-02", "exp_02"),
             ("EXP-03", "exp_03"), ("EXP-05", "exp_05"), ("EXP-06", "exp_06")]
    S = {t: stat(e) for t, e in conds}
    focus = {"EXP-03", "EXP-06"}

    fig, (axa, axb) = plt.subplots(1, 2, figsize=(7.0, 2.9))
    for ax, key, lbl, ttl in (
            (axa, "acc@1", "Task A accuracy @1 (%)",
             "(a) Naming the root cause"),
            (axb, "hop completeness", "Task B hop completeness",
             "(b) Reconstructing the chain")):
        vals = [S[t][key] for t, _ in conds]
        names = [t for t, _ in conds]
        cols = [FOCUS if n in focus else CONTEXT for n in names]
        bars = ax.bar(names, vals, color=cols, edgecolor=INK, linewidth=0.7,
                      width=0.66)
        for n, b in zip(names, bars):
            if n in focus:
                b.set_hatch(HATCH_A if n == "EXP-03" else HATCH_B)
        _tidy(ax, ylabel=lbl, title=ttl)
        ax.tick_params(axis="x", rotation=30)
        # direct-label only the two the argument is about
        for n, b, v in zip(names, bars, vals):
            if n in focus:
                ax.annotate(f"{v:.2f}" if key != "acc@1" else f"{v:.0f}%",
                            (b.get_x() + b.get_width() / 2, v),
                            textcoords="offset points", xytext=(0, 3),
                            ha="center", fontsize=8, color=INK)
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=FOCUS, edgecolor=INK,
                             hatch=HATCH_A, label="EXP-03 statistical"),
               plt.Rectangle((0, 0), 1, 1, facecolor=FOCUS, edgecolor=INK,
                             hatch=HATCH_B, label="EXP-06 proposed"),
               plt.Rectangle((0, 0), 1, 1, facecolor=CONTEXT, edgecolor=INK,
                             label="other conditions")]
    # Below the rotated tick labels, not on top of them.
    fig.legend(handles=handles, loc="upper center", ncol=3,
               bbox_to_anchor=(0.5, 0.10))
    fig.subplots_adjust(bottom=0.30, wspace=0.30)
    fig.savefig(OUT / "F1_task_a_vs_task_b.pdf")
    fig.savefig(OUT / "F1_task_a_vs_task_b.png")
    plt.close(fig)
    return "F1_task_a_vs_task_b"


# ------------------------------------------------------------------- F2
def f2_depth_curve():
    """Depth saturates at three hops. Two panels, shared x, no twin axis."""
    pts = [(1, "abl_01"), (2, "abl_02"), (3, "abl_03"), (5, "exp_06")]
    S = {h: stat(e) for h, e in pts}
    hops = [h for h, _ in pts]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.7), sharex=True)
    for ax, key, lbl, ttl in (
            (ax1, "acc@1", "Task A accuracy @1 (%)", "(a) Naming the cause"),
            (ax2, "exact match", "Task B exact match (%)",
             "(b) Whole-chain recovery")):
        y = [S[h][key] for h in hops]
        sd = [S[h]["_sd"].get(key, 0) or 0 for h in hops]
        ax.errorbar(hops, y, yerr=sd, color=INK, linewidth=1.6,
                    marker="o", markersize=5, markerfacecolor="white",
                    markeredgecolor=INK, markeredgewidth=1.2,
                    capsize=2.5, elinewidth=0.8, ecolor=INK_2)
        # the saturation point is the claim: mark where the curve flattens
        ax.axvspan(3, 5, color=GRID, alpha=0.55, lw=0)
        ax.annotate("flat", (4, min(y) + 0.06 * (max(y) - min(y))),
                    ha="center", fontsize=8, color=INK_2)
        _tidy(ax, ylabel=lbl, xlabel="maximum hops searched", title=ttl)
        ax.set_xticks(hops)
    fig.savefig(OUT / "F2_depth_curve.pdf")
    fig.savefig(OUT / "F2_depth_curve.png")
    plt.close(fig)
    return "F2_depth_curve"


# ------------------------------------------------------------------- F3
def f3_per_class_heatmap():
    """Per-class F1 as a grid of magnitude: one ordered grey ramp."""
    conds = ["exp_01", "exp_02", "exp_03", "exp_05", "exp_06"]
    labels = ["EXP-01", "EXP-02", "EXP-03", "EXP-05", "EXP-06"]
    classes = sorted(evaluate(merge("exp_06", 42))["task_a"]["per_class"])
    M = np.zeros((len(classes), len(conds)))
    for j, e in enumerate(conds):
        agg = METRICS / f"{e}_aggregate.json"
        if agg.exists():
            pc = {r["class"]: r["f1"] for r in
                  json.load(open(agg, encoding="utf-8"))["per_class"]}
        else:
            pc = {k: v["f1"] for k, v in
                  evaluate(merge(e, 42))["task_a"]["per_class"].items()}
        for i, c in enumerate(classes):
            M[i, j] = pc.get(c, np.nan)

    fig, ax = plt.subplots(figsize=(5.4, 3.0))
    im = ax.imshow(M, cmap="Greys", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(labels)), labels, rotation=30, ha="right")
    ax.set_yticks(range(len(classes)),
                  [c.replace("_", " ").title() for c in classes])
    # value in every cell: a heatmap is unreadable in grayscale without them
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center",
                    fontsize=7.5,
                    color="white" if M[i, j] > 0.55 else INK)
    ax.set_title("Per-class F1", color=INK, loc="left", pad=8)
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.03)
    cb.outline.set_edgecolor(INK_2); cb.ax.tick_params(labelsize=7)
    cb.set_label("F1", fontsize=8, color=INK)
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(False)
    fig.savefig(OUT / "F3_per_class_f1.pdf")
    fig.savefig(OUT / "F3_per_class_f1.png")
    plt.close(fig)
    return "F3_per_class_f1"


# ------------------------------------------------------------------- F4
def f4_failure_taxonomy():
    """Part-to-whole per condition: horizontal stacked bar, hatched."""
    path = ROOT / "results" / "tables" / "error_analysis.json"
    if not path.exists():
        return None
    data = json.load(open(path, encoding="utf-8"))
    modes = ["UNREACHABLE", "ABSTAINED", "RESIDUAL_MISS", "ABSORBING",
             "CONFUSION"]
    hatches = [HATCH_A, "..", HATCH_B, "xx", ""]
    fills = [RAMP[1], RAMP[2], RAMP[3], RAMP[4], RAMP[6]]

    # Reverse so the first condition reads at the top: barh stacks upward.
    data = list(reversed(data))
    names = [d["exp"].upper().replace("_", "-") for d in data]
    fig, ax = plt.subplots(figsize=(6.6, 3.1))
    left = np.zeros(len(data))
    for m, h, f in zip(modes, hatches, fills):
        w = np.array([d["modes"][m] for d in data], float)
        ax.barh(names, w, left=left, color=f, edgecolor=INK, linewidth=0.7,
                hatch=h, height=0.62,
                label=m.replace("_", " ").title())
        left += w
    for i, d in enumerate(data):
        ax.annotate(f"{d['n_errors']} errors", (left[i], i),
                    textcoords="offset points", xytext=(5, 0),
                    va="center", fontsize=7.5, color=INK_2)
    _tidy(ax, xlabel="cases in error", title="Failure taxonomy (seed 42)",
          ygrid=False)
    ax.xaxis.grid(True); ax.set_axisbelow(True)
    ax.set_xlim(0, left.max() * 1.20)
    # Outside the axes: inside, it sat on top of the two longest bars.
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=5,
              columnspacing=1.1, handlelength=1.6)
    fig.savefig(OUT / "F4_failure_taxonomy.pdf")
    fig.savefig(OUT / "F4_failure_taxonomy.png")
    plt.close(fig)
    return "F4_failure_taxonomy"


# ------------------------------------------------------------------- F5
def f5_critical_difference():
    """Nemenyi critical-difference diagram - the standard post-hoc figure.

    Conditions are placed on a mean-rank axis; any two joined by a bar are NOT
    distinguishable at the critical difference. It is the only form that shows
    both the ranking and which parts of it are real.
    """
    path = METRICS / "omnibus.json"
    if not path.exists():
        return None
    j = json.load(open(path, encoding="utf-8"))
    seed = sorted(j["per_seed"])[0]
    nm = j["per_seed"][seed]["nemenyi"]
    ranks = dict(sorted(nm["mean_ranks"].items(), key=lambda kv: kv[1]))
    cd = nm["critical_difference"]
    names = [k.upper().replace("_", "-") for k in ranks]
    vals = list(ranks.values())

    # Canonical Demsar layout: the better half of the ranking leaves its
    # labels to the right, the worse half to the left, each on its own row with
    # a horizontal leader. An alternating two-row scheme collides as soon as
    # three conditions cluster, which is exactly what happens here around
    # rank 2.2-2.8.
    n = len(names)
    fig, ax = plt.subplots(figsize=(7.0, 3.0))
    span = max(vals) - min(vals)
    lo, hi = min(vals) - 0.25 * span, max(vals) + 0.25 * span
    ax.set_xlim(hi, lo)                      # rank 1 (best) on the right
    rows = int(np.ceil(n / 2))
    ax.set_ylim(-(rows + 1.2), 2.4)

    ax.hlines(0, lo, hi, color=INK, linewidth=1.2)
    for t in np.arange(np.ceil(lo), np.floor(hi) + 0.01):
        ax.vlines(t, 0, 0.12, color=INK, linewidth=0.9)
        ax.text(t, 0.2, f"{t:.0f}", ha="center", fontsize=8, color=INK_2)

    order = list(zip(names, vals))           # already sorted best -> worst
    best, worst = order[:rows], order[rows:]
    # The axis is inverted so rank 1 (best) sits on the RIGHT. Labels must
    # leave on the side their value already occupies, or every leader crosses
    # the whole figure.
    for i, (nm_, v) in enumerate(best):      # low ranks -> right edge
        y = -(i + 1)
        ax.plot([v, v, lo], [0, y, y], color=INK, linewidth=0.9)
        ax.text(lo, y, f"  {nm_}  ({v:.2f})", ha="left", va="center",
                fontsize=8, color=INK)
    for i, (nm_, v) in enumerate(worst):     # high ranks -> left edge
        y = -(len(worst) - i)
        ax.plot([v, v, hi], [0, y, y], color=INK, linewidth=0.9)
        ax.text(hi, y, f"{nm_}  ({v:.2f})  ", ha="right", va="center",
                fontsize=8, color=INK)

    # cliques: runs of consecutive conditions closer together than the CD
    y = 0.62
    i = 0
    while i < n:
        j2 = i
        while j2 + 1 < n and vals[j2 + 1] - vals[i] < cd:
            j2 += 1
        if j2 > i:
            ax.hlines(y, vals[i], vals[j2], color=INK, linewidth=3.0)
            y += 0.30
        i += 1

    ax.annotate("", xy=(lo + cd, 2.0), xytext=(lo, 2.0),
                arrowprops=dict(arrowstyle="|-|", lw=1.0, color=INK))
    ax.text(lo + cd / 2, 2.12, f"CD = {cd:.2f}", ha="center", fontsize=8,
            color=INK)
    ax.set_title("Nemenyi critical difference, per-case Task B path F1 "
                 f"(seed {seed})\nconditions joined by a bar are not "
                 "distinguishable", color=INK, loc="left", pad=8,
                 fontsize=9)
    ax.axis("off")
    fig.savefig(OUT / "F5_critical_difference.pdf")
    fig.savefig(OUT / "F5_critical_difference.png")
    plt.close(fig)
    return "F5_critical_difference"


# ------------------------------------------------------------------- F6
def f6_seed_variance():
    """Per-seed accuracy with the mean, for conditions run three times."""
    conds = [("EXP-01", "exp_01"), ("EXP-02", "exp_02"), ("EXP-06", "exp_06"),
             ("ABL-01", "abl_01"), ("ABL-02", "abl_02"), ("ABL-03", "abl_03"),
             ("ABL-06", "abl_06"), ("ABL-07", "abl_07")]
    fig, ax = plt.subplots(figsize=(6.6, 2.9))
    for i, (t, e) in enumerate(conds):
        h = json.load(open(METRICS / f"{e}_aggregate.json",
                           encoding="utf-8"))["headline"]["acc@1"]
        per = list(h["per_seed"].values())
        ax.hlines(i, min(per), max(per), color=MUTED, linewidth=1.2, zorder=1)
        ax.scatter(per, [i] * len(per), s=26, facecolor="white",
                   edgecolor=INK, linewidth=1.1, zorder=3, label=None)
        ax.scatter([h["mean"]], [i], s=46, marker="D", color=FOCUS,
                   edgecolor=INK, linewidth=0.8, zorder=4)
        ax.annotate(f"sd {h['sd']:.2f}", (max(per), i),
                    textcoords="offset points", xytext=(8, 0), va="center",
                    fontsize=7.5, color=INK_2)
    ax.set_yticks(range(len(conds)), [t for t, _ in conds])
    ax.invert_yaxis()
    _tidy(ax, xlabel="Task A accuracy @1 (%)",
          title="Seed variance at temperature 0.0", ygrid=False)
    ax.xaxis.grid(True); ax.set_axisbelow(True)
    handles = [plt.Line2D([], [], marker="o", color="none",
                          markerfacecolor="white", markeredgecolor=INK,
                          markersize=6, label="individual seed"),
               plt.Line2D([], [], marker="D", color="none",
                          markerfacecolor=FOCUS, markeredgecolor=INK,
                          markersize=7, label="three-seed mean")]
    ax.legend(handles=handles, loc="lower right")
    fig.savefig(OUT / "F6_seed_variance.pdf")
    fig.savefig(OUT / "F6_seed_variance.png")
    plt.close(fig)
    return "F6_seed_variance"


# ------------------------------------------------------------------- F7
def f7_risk_coverage():
    """Risk-coverage: accuracy against the share of cases answered.

    Emphasis form, not categorical. The proposed condition is the subject and
    the baselines are context, so one dark line carries the argument and the
    rest recede -- a full palette would bury the comparison the figure exists
    to make. All conditions are scored on the SAME covered subset at each
    threshold, so the lines are paired at every point.
    """
    path = METRICS / "selective.json"
    if not path.exists():
        return None
    j = json.load(open(path, encoding="utf-8"))
    seed = sorted(j["per_seed"])[0]
    pts = j["per_seed"][seed]["points"]
    pts = [p for p in pts if p["n"] >= 10]        # ignore the noisy tail
    cov = [100 * p["coverage"] for p in pts]

    fig, ax = plt.subplots(figsize=(5.8, 3.2))
    styles = [("exp_03", "EXP-03 statistical", (0, (5, 2))),
              ("exp_02", "EXP-02 vector RAG", (0, (1, 1.6))),
              ("exp_01", "EXP-01 flat LLM", (0, (3, 1, 1, 1)))]
    for key, lbl, dash in styles:
        ax.plot(cov, [100 * p[f"acc_{key}"] for p in pts], color=MUTED,
                linewidth=1.3, linestyle=dash, label=lbl)
    ax.plot(cov, [100 * p["accuracy"] for p in pts], color=INK, linewidth=2.2,
            label="EXP-06 proposed", zorder=5)

    # the operating point the argument uses
    op = next((p for p in pts if abs(p["threshold"] - 0.90) < 1e-9), None)
    if op:
        x, y = 100 * op["coverage"], 100 * op["accuracy"]
        ax.scatter([x], [y], s=42, marker="o", facecolor="white",
                   edgecolor=INK, linewidth=1.5, zorder=6)
        ax.annotate(f"confidence >= 0.90\n{y:.1f}% on {x:.0f}% of cases",
                    (x, y), textcoords="offset points", xytext=(14, -46),
                    fontsize=7.5, color=INK,
                    arrowprops=dict(arrowstyle="-", lw=0.7, color=INK_2))
    _tidy(ax, xlabel="coverage: share of cases answered (%)",
          ylabel="accuracy on answered cases (%)",
          title=f"Risk-coverage trade-off (seed {seed})")
    ax.legend(loc="lower left", ncol=1)
    fig.savefig(OUT / "F7_risk_coverage.pdf")
    fig.savefig(OUT / "F7_risk_coverage.png")
    plt.close(fig)
    return "F7_risk_coverage"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    made = [f for f in (f1_reversal(), f2_depth_curve(), f3_per_class_heatmap(),
                        f4_failure_taxonomy(), f5_critical_difference(),
                        f6_seed_variance(), f7_risk_coverage()) if f]
    print(f"wrote {len(made)} figures to results/figures/ (PDF + PNG each)")
    for m in made:
        print(f"  {m}")


if __name__ == "__main__":
    main()
