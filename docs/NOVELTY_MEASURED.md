# Two Measured Contributions

**Status:** Both implemented, run, and verified against stored results
**Date:** 30 September 2026
**Scope:** These are contributions the *results* produced, not claims the proposal made in advance. Each is stated with the evidence that supports it and the limit beyond which it does not hold.

---

## Why these two

The study's headline comparison ends awkwardly: the proposed framework (EXP-06) attributes root causes **12 points less accurately** than a statistical baseline (EXP-03), significantly, in every seed. Two of the findings below speak directly to that, and neither is special pleading — both are measurements that the accuracy table cannot express.

| Contribution | What it measures | Why the accuracy table cannot show it |
|---|---|---|
| **1. Counterfactual necessity** | whether each step of an explanation carries the conclusion | accuracy scores the *answer*, never the *reasoning* |
| **2. Selective prediction** | whether confidence is informative enough to gate deployment | accuracy assumes a system that must answer everything |

---

# Contribution 1 — Counterfactual necessity as an explainability metric

## The gap

Work on explainable AI almost always evaluates explanations for **plausibility**: does a human find this convincing, does it resemble a reference. That leaves the central question unasked. An explanation can be plausible and still contain steps that did no work — decoration that makes the output look more reasoned than it is.

The question that matters for a causal explanation is **necessity**: if a step were removed, would the conclusion change?

## The instrument

For every case the framework answered correctly, each non-terminal node of the retrieved path is **suppressed** — removed from the activated set so no path may use it — and retrieval is re-run. Three outcomes:

| Outcome | Meaning |
|---|---|
| **CRITICAL** | no path survives, or the root changes — the step carries the diagnosis |
| **REROUTED** | a different path reaches the same root — sufficient but not necessary |
| **INERT** | same path, same root — the step did no work for this case |

The test deliberately calls **no language model**. It isolates what the graph contributes, leaving the model's selection fixed; running it through the model would confound the two.

## The result

**44 correctly-answered cases, 100 suppressed steps:**

| Outcome | Steps | Share |
|---|---:|---:|
| CRITICAL | 85 | **85.0%** |
| REROUTED | 15 | 15.0% |
| **INERT** | **0** | **0.0%** |

**No step in any explanation was inert.** Every node the framework put in front of a reader was load-bearing: remove it and either the conclusion changes or the chain cannot be built.

The structure of the 15% is as informative as the 85%:

| Node | Steps | CRITICAL | REROUTED |
|---|---:|---:|---:|
| `DemandRateSurge` | 24 | 100% | 0% |
| `OpenStockout` | 16 | 100% | 0% |
| **`EarlyDepletion`** | **15** | **0%** | **100%** |
| `HolidayEvent` | 10 | 100% | 0% |
| `LateReplenishment` | 8 | 100% | 0% |
| `ReplenishmentFailure` | 8 | 100% | 0% |
| `UnderstatedForecast` | 7 | 100% | 0% |
| `PromoEvent` | 5 | 100% | 0% |
| `ChronicUnderstock` | 4 | 100% | 0% |
| `PrecipitationAnomaly` | 3 | 100% | 0% |

**Every rerouted step is `EarlyDepletion`, and all of them.** That is not noise — it is D-014. When the direct edge `DemandRateSurge -> ExtendedStockout` was added, a surge gained a second route to the symptom, so suppressing `EarlyDepletion` leaves the conclusion reachable by the alternative. The ablation recovers a design decision from the data without being told about it, which is the strongest available evidence that it measures what it claims to.

There is also a depth gradient:

| Position in chain | Steps | Critical |
|---|---:|---:|
| 0 (the root) | 44 | **100.0%** |
| 1 | 39 | 87.2% |
| 2 | 17 | 41.2% |

Roots are always necessary. Intermediate steps closer to the symptom are likelier to have alternatives — which is what a graph with redundancy should look like.

## What this contributes

1. **A metric, not a result.** The procedure applies to any system that produces a structured explanation over a graph. It requires no human raters and no model calls.
2. **A falsifiable claim about explanations.** "0% inert" is the kind of statement that could have come out badly. A system padding its chains would have shown it.
3. **It answers a question accuracy cannot.** EXP-06 loses Task A to EXP-03. But EXP-03 produces hop completeness **0.050** — two-node stubs with nothing to ablate. There is no necessity question to ask of it.

## Limits

- Necessity is measured **with respect to this graph**. A step is critical because no alternative path exists *here*; a richer ontology could reroute around it.
- Only correctly-answered cases are tested. Whether incorrect explanations are also non-inert is a separate question.
- Retrieval counterfactual only. It does not test whether the *model* would have chosen differently.

**Reproduce:** `python -m src.reporting.explainability` → `results/tables/EXPLAINABILITY.md`

---

# Contribution 2 — Selective prediction: what the framework is worth when it may decline

## The gap

The headline comparison scores every condition on every case, which presumes a deployment that must answer everything. Triage does not work that way: a planner wants confident cases routed automatically and the rest sent to a person. The question is then **how accurate on the part it actually answers, and how much does it answer** — the risk-coverage trade-off.

This is where a calibration figure earns its keep. EXP-06 has the best calibration in the study (**ECE 0.028** against EXP-03's 0.094), and calibration is only useful if it supports a decision.

## Method

The confidence threshold is swept from 0 to 1. At each point the covered subset is chosen **by EXP-06**, and every baseline is re-scored **on that same subset**, so the comparison stays paired at every threshold.

## The result

Seed 42, all conditions scored on the same covered cases:

| Confidence ≥ | Coverage | **EXP-06** | EXP-03 | EXP-02 | EXP-01 |
|---|---:|---:|---:|---:|---:|
| 0.00 | 93% | 87.1% | **90.3%** | 75.3% | 59.1% |
| 0.85 | 73% | 89.0% | **90.4%** | 76.7% | 68.5% |
| **0.90** | **40%** | **92.5%** | 90.0% | 87.5% | 87.5% |

**EXP-06's accuracy rises as the bar rises; EXP-03's does not.** Across three seeds, at confidence ≥ 0.90:

| Seed | n | EXP-06 | EXP-03 | Difference |
|---|---:|---:|---:|---:|
| 42 | 40 | 92.5% | 90.0% | +2.5 |
| 43 | 36 | 94.4% | 91.7% | +2.8 |
| 44 | 40 | **97.5%** | 92.5% | **+5.0** |

The direction is the same in all three seeds. **It is not statistically significant** — pooled across seeds, 9 fixes against 5 breaks, p = 0.424. The contribution is the *shape of the curve*, not the crossover.

The shape is captured by the correlation between threshold and accuracy on the covered subset:

| Condition | seed 42 | seed 43 | seed 44 |
|---|---:|---:|---:|
| **EXP-06** | +0.264 | +0.769 | +0.477 |
| **EXP-03** | **−0.229** | **−0.190** | **−0.060** |
| EXP-02 | +0.264 | +0.465 | +0.370 |
| EXP-01 | +0.770 | +0.771 | +0.766 |

**EXP-03's correlation is negative in every seed.** Its accuracy does not improve where EXP-06 is confident — it is uniformly good and offers no signal on which of its own answers to trust. A system with a flat risk-coverage curve cannot be deployed selectively at all: no threshold buys anything.

## The caveat that must be stated

**EXP-01's correlation is the highest of any condition (+0.77 in all three seeds).** EXP-01 has no special self-knowledge here — it is being scored on subsets *EXP-06* selected. That EXP-01 also improves steeply on those subsets means the confident subset is **easier for language-model-based methods generally**, not that EXP-06 has uniquely privileged insight into its own correctness.

So the defensible claim is narrower than "EXP-06 knows when it is right":

> EXP-06's confidence separates cases that language-model reasoning handles well from those it does not, at a useful operating point (36–40% coverage at 92–98% accuracy). EXP-03, though more accurate overall, provides no such separation — its accuracy is flat across every threshold, so it cannot be operated selectively.

Stated that way it survives scrutiny. Stated as "we beat EXP-03" it does not.

## What this contributes

1. **A deployment-relevant evaluation** for causal RCA, where the realistic mode is triage rather than full automation.
2. **An operating point.** At confidence ≥ 0.90 the framework answers 36–40% of cases at 92–98% accuracy, exceeding EXP-03 on that subset in all three seeds.
3. **A use for calibration.** ECE 0.028 is usually reported and left there. This shows what it buys — and, via EXP-03's flat curve, what poor calibration costs even a more accurate system.

## Limits

- Not significant at n = 36–40 per seed. Reported as consistent in direction only.
- Confidence is **self-reported** by the model, not a learned estimator.
- Part of the effect is case difficulty, not self-knowledge (see the caveat).
- The threshold 0.90 was chosen after seeing the curve. On a held-out set it would need to be fixed in advance.

**Reproduce:** `python -m src.evaluation.selective` → `results/metrics/selective.json`, figure `F7_risk_coverage`

---

## Where these sit among the study's contributions

| # | Contribution | Status |
|---|---|---|
| 1 | Derived ground truth from onset-hour attribution, no manual annotation | proposal |
| 2 | Multi-hop causal chains, not single-step classification | proposal |
| 3 | Edge-level grounding — every claim cites a verifiable edge | proposal |
| 4 | **Counterfactual necessity as an explainability metric** | **measured** |
| 5 | **Selective prediction / risk-coverage for causal RCA** | **measured** |
| 6 | Derived-label circularity diagnostic (EXP-04 as an instrument) | measured |
| 7 | Provider non-determinism quantified at `temperature: 0.0` | measured |
| 8 | Component decomposition, including two null results | measured |

Contributions 4 to 8 came out of running the study rather than designing it. That is worth saying plainly in the thesis: they are findings, and several of them — the two null results especially — are the kind a study can only produce by being willing to report them.
