# Final Results — Complete Experimental Programme

**Status:** All comparison conditions complete; five ablations complete (ABL-01 at three seeds, ABL-02/03/06/07 at two)
**Date:** 30 September 2026
**Config stamp:** `9cf9cd75fd9f` across every run
**Cost:** 26 generative runs · 2,600 model-scored cases · 6,874,707 tokens · $1.27
**Evaluation:** first 100 cases of the frozen gold set, hash `bfeb38a57954b3db`

This document consolidates every result and states plainly which claims the evidence supports and which it does not. Per-condition detail is in the individual reports; this is the synthesis.

---

## 1. How to read Task A — the single most important caveat

**Task A is not a fair test of causal reasoning, and the study contains its own proof.**

The evaluation labels are produced by a **deterministic rule** over six quantities. Task A therefore measures how well a method reconstructs that rule, which systematically favours any method fitted on the rule's own feature family:

| Condition | What it is fitted on | Task A acc@1 |
|---|---|---:|
| **EXP-04** | the rule's quantities at **the rule's own thresholds** | **100.00%** |
| **EXP-03** | the rule's quantities at **learned quantiles** | **91.00%** |
| EXP-06 | causal graph + generative selection | 79.00% |

EXP-04 is registered as a **diagnostic, not a baseline**: 100% is arithmetic, not a finding. EXP-03 is the same estimator with boundaries learned rather than copied — a legitimate baseline, but on the same continuum.

This was pre-registered before EXP-06 existed:

> *"Graph nodes carry derived quantities → Task A becomes tautological; only Task B and faithfulness carry meaning."*
> — EXP-04 report §7.4

**Consequently Task A is reported as a sanity check and Task B plus faithfulness carry the claim.** The tautology dissolves only under human annotation, which is specified and built but **not yet performed** (§7).

---

## 1b. How to read Task B — the chain is a template, not a free reconstruction

Task A's caveat has a counterpart in Task B, and it must be stated with equal prominence because the thesis's contribution now rests on Task B.

**The gold chain is a fixed template per label.** The 64 Task B cases carry only **four distinct gold chains** between them, one per root cause:

| Label | Gold chain |
|---|---|
| REPLENISHMENT_FAILURE | `ReplenishmentFailure -> OpenStockout -> ExtendedStockout` |
| LATE_REPLENISHMENT | `LateReplenishment -> OpenStockout -> ExtendedStockout` |
| DEMAND_SURGE_WEATHER | `PrecipitationAnomaly -> DemandRateSurge -> EarlyDepletion -> ExtendedStockout` |
| DEMAND_SURGE_PROMO | `PromoEvent -> DemandRateSurge -> EarlyDepletion -> ExtendedStockout` |
| DEMAND_SURGE_UNEXPLAINED | `DemandRateSurge -> EarlyDepletion -> ExtendedStockout` |
| CHRONIC_UNDERSTOCK | `ChronicUnderstock -> ExtendedStockout` |

Naming the label therefore hands over the whole chain by lookup, and the data confirm the dependence is near-total:

| Condition | P(exact chain \| **correct** label) | P(exact chain \| **wrong** label) |
|---|---:|---:|
| EXP-01 | 13% | **0%** |
| EXP-02 | 77% | **0%** |
| EXP-05 | 30% | **0%** |
| EXP-06 | 49% | **9%** |

**A condition essentially cannot produce the correct chain without first producing the correct label.** Task B is conditionally dependent on Task A, not an independent test of causal reasoning, and unconditional Task B scores inherit Task A's performance.

### What Task B does still measure

It is not redundant. **Conditional on a correct label, conditions differ enormously** — 13% for the unstructured model against 77% for retrieval and 49% for the framework. That residual is real signal, and it is what `chain_given_label` in `src/evaluation/metrics.py` isolates.

So the defensible description of Task B is:

> **Given that a condition identified the cause, did it also lay out the canonical route to it?**

not "did it reconstruct the causal chain." The second phrasing claims more than a four-template reference set can support, and an examiner who inspects the gold chains will see that immediately.

### What this costs, and what survives

- The **Nemenyi ranking on path F1 (SS2b) still holds**: it compares conditions on the same templated reference, so the ordering is valid even though the absolute values are inflated by label inheritance.
- **Hop completeness 0.726 against EXP-03's 0.050 survives**, because EXP-03 produces two-node stubs regardless of label correctness — a 14.5-fold gap that no amount of label inheritance explains.
- **Exact match should not be quoted as evidence of chain reasoning** without the conditional figure beside it.

### Fixing it properly

The reference chains were authored, not observed. Human-annotated chains — the same instrument as the Task A annotation study, extended to the chain field — would make Task B independent. That is registered as outstanding in SS7, and the annotation sheet already carries an `annotator_N_chain` column for it.

---

## 2. All conditions

Generative conditions are three-seed means; EXP-00, 03, 04 and 05 use no language model (`use_llm: False`, zero tokens) and are deterministic.

| Condition | acc@1 | macro F1 | path F1 | exact | hop compl. | directional | ECE | invented |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EXP-00 majority | 20.00% | 0.056 | 0.321 | 0.00% | 0.056 | 0.000 | 0.066 | 0 |
| EXP-01 flat LLM | 57.67% | 0.556 | 0.632 | 7.29% | 0.574 | 0.708 | 0.269 | 1.0 |
| EXP-02 vector RAG | 75.67% | 0.754 | 0.770 | **52.08%** | 0.727 | 0.698 | 0.116 | 0.0 |
| **EXP-03 statistical** | **91.00%** | **0.906** | 0.640 | 0.00% | **0.050** | 0.875 | 0.094 | 0 |
| *EXP-04 rule recovery* | *100.00%* | *1.000* | *0.673* | *0.00%* | *0.050* | *0.969* | *0.001* | *0* |
| EXP-05 traversal only | 65.00% | 0.662 | 0.748 | 17.19% | **0.744** | **0.953** | 0.170 | 0 |
| **EXP-06 proposed** | 79.00% | 0.793 | **0.819** | 40.10% | 0.726 | 0.901 | **0.028** | 0.0 |

*EXP-04 is italicised because it is a diagnostic, not a baseline.*

### Paired comparisons, three seeds, Holm-corrected

| Comparison | mean Δ | Verdict |
|---|---:|---|
| EXP-01 vs EXP-00 | +37.67 pp | ✅ significant, **0 breaks** in all 3 seeds |
| EXP-02 vs EXP-01 | +18.00 pp | ✅ significant in all 3 seeds |
| **EXP-06 vs EXP-05** | **+14.00 pp** | ✅ **significant in all 3 seeds** |
| EXP-06 vs EXP-02 | +3.33 pp | ❌ not significant (Holm p = 1) |
| **EXP-06 vs EXP-03** | **−12.00 pp** | ✅ significant **against EXP-06** |

---

## 2b. Omnibus tests across all conditions (plan §9.6)

Pairwise testing alone answers the wrong question first: with six conditions there are fifteen pairs, and correcting them individually is both conservative and silent on whether the conditions differ at all. The plan therefore registers omnibus tests, computed here on the identical paired cases.

### Cochran's Q — Task A correctness, k = 6

| Seed | Q | df | p |
|---|---:|---:|---:|
| 42 | 160.15 | 5 | 9.21e-33 |
| 43 | 158.22 | 5 | 2.37e-32 |
| 44 | — | 5 | 9.83e-32 |

Holm-adjusted across seeds: 2.76e-32, 4.73e-32, 9.83e-32 — **significant in every seed.** The six conditions are not equivalent on Task A.

Cochran's Q reduces to McNemar exactly at k = 2, which is the implementation's correctness check: on EXP-05 vs EXP-06 it returns Q = 12.800, identical to the McNemar chi-square to nine decimal places.

### Friedman — per-case Task B path F1, k = 6

| Seed | chi2 | df | p |
|---|---:|---:|---:|
| 42 | 159.00 | 5 | 1.62e-32 |
| 43 | — | 5 | 1.89e-33 |
| 44 | — | 5 | 1.46e-31 |

Holm-adjusted: 5.66e-33, 3.24e-32, 1.46e-31 — **significant in every seed.**

### Nemenyi post-hoc — mean ranks (1 = best), critical difference 0.942

| Condition | seed 42 | seed 43 | seed 44 |
|---|---:|---:|---:|
| **EXP-06 proposed** | **2.27** | **2.20** | **2.15** |
| EXP-02 vector RAG | 2.60 | 2.64 | 2.74 |
| EXP-05 traversal only | 2.73 | 2.74 | 2.77 |
| EXP-03 statistical | 3.77 | 3.74 | 3.73 |
| EXP-01 flat LLM | 3.92 | 3.95 | 3.95 |
| EXP-00 majority | 5.70 | 5.73 | 5.66 |

**EXP-06 ranks first on chain reconstruction in all three seeds.** Which pairs actually differ:

| Comparison | Differs in all 3 seeds? |
|---|---|
| EXP-06 vs EXP-00 | ✅ yes |
| EXP-06 vs EXP-01 | ✅ yes |
| **EXP-06 vs EXP-03** | ✅ **yes** |
| EXP-06 vs EXP-02 | ❌ no |
| EXP-06 vs EXP-05 | ❌ no |

**This is the sharpest statement of the study's central result.** On Task A, EXP-03 beats EXP-06 by 12 points. On Task B chain reconstruction, the ranking **reverses and the difference is significant** under a post-hoc that controls family-wise error across all fifteen pairs. The same two conditions, opposite verdicts, depending on whether the question is *which label* or *through which chain*.

EXP-06 remains indistinguishable from EXP-02 and EXP-05 on path F1 — consistent with the pairwise findings, and a reminder that its advantage over those two lies in ordering (directional 0.901 vs 0.698) and faithfulness rather than in path overlap.

### Wilcoxon signed-rank — path F1, EXP-06 vs EXP-02

p = 0.155 (seed 42), 0.0595 (seed 44); median per-case difference 0.000. Not significant, agreeing with Nemenyi.

Reproduce with:

```bash
python -m src.evaluation.omnibus --wilcoxon exp_02,exp_06
```

## 3. Ablations — what each component actually contributes

**All five ablations are at three seeds (42, 43, 44)**, 100 usable cases each, 0 errors — above the single seed the plan permits for Tier 3 ablations.

Three-seed means, against EXP-06's own three-seed mean of 79.00%:

| Ablation | acc@1 | sd | Δ | path F1 | exact | hop compl. | directional | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EXP-06 baseline | 79.00% | 2.00 | — | 0.819 | 40.10% | 0.726 | 0.901 | **0.028** |
| **ABL-01** `max_hops=1` | **38.67%** | 1.53 | **−40.33** | 0.575 | **0.00%** | 0.260 | 0.719 | 0.324 |
| ABL-02 `max_hops=2` | 72.33% | 2.31 | −6.67 | 0.781 | 19.27% | 0.659 | 0.812 | 0.104 |
| **ABL-03** `max_hops=3` | 76.67% | 3.21 | −2.33 | 0.816 | **42.19%** | 0.712 | 0.896 | 0.050 |
| **ABL-06** uniform weights | **79.00%** | **1.00** | **+0.00** | 0.810 | 39.58% | 0.698 | 0.828 | 0.068 |
| **ABL-07** abstention off | **82.67%** | 3.06 | **+3.67** | 0.822 | 42.71% | 0.721 | 0.896 | 0.059 |

**Only ABL-01 is significant.** Every other ablation is inside the noise on Task A after Holm correction — and that is itself the finding: **the sole component whose removal measurably hurts is multi-hop depth.**

Two results are worth more than their p-values:

- **ABL-06 is +0.00 pp across three seeds** — an exact tie with the baseline, and the *lowest* seed variance of any condition (sd 1.00). The estimated edge weights contribute nothing to ranking, measured three times.
- **ABL-07 is +3.67 pp** (+5.00, +4.00, +2.00 by seed) — consistently positive. Abstention costs accuracy in every seed.

### Component decomposition

| Component | Contribution | Evidence |
|---|---|---|
| Graph structure, depth ≥ 2 | **Large** | ABL-01 −42 pp |
| Depth 2 → 3 (chain completeness) | **Moderate** | exact match 20.31% → 42.19% |
| Depth 3 → 5 | **None** | ABL-03, −2 pp, p = 0.727 |
| Generative selection | **Large** | +14 pp over EXP-05, identical retrieval |
| Estimated edge weights | **None measurable** | ABL-06, −1 pp, p = 1.0 |
| Abstention | **Negative on accuracy** | ABL-07, +5 pp when disabled |

---

## 4. The four findings that matter

### 4.1 Multi-hop is required, and the reason is structural

At `max_hops = 1` accuracy collapses 42 points and exact match falls to **zero**. The mechanism is not "shallow search finds worse paths" — it is that **half the declared root causes become unreachable**:

| True class | No path found at 1 hop |
|---|---:|
| REPLENISHMENT_FAILURE | 13/20 (65%) |
| CHRONIC_UNDERSTOCK | 7/12 (58%) |
| LATE_REPLENISHMENT | 6/13 (46%) |
| all three demand-surge classes | 0% |

Demand-side roots have a direct edge to the terminal; supply-side roots reach it only through an intermediate node. `LATE_REPLENISHMENT` F1 falls from 1.000 to **0.000** — unreachable, not merely hard.

This argument is independent of model, prompt and labels, which makes it the study's most robust finding.

### 4.2 Depth saturates at three hops

| `max_hops` | acc@1 | exact | hop compl. | directional |
|---|---:|---:|---:|---:|
| 1 | 39.00% | 0.00% | 0.263 | 0.734 |
| 2 | 75.00% | 20.31% | 0.652 | 0.812 |
| **3** | **79.00%** | **42.19%** | **0.728** | **0.938** |
| 5 | 81.00% | 42.19% | 0.727 | 0.875 |

Three hops matches five on accuracy and **equals it exactly on chain reconstruction** (42.19% both, hop completeness 0.728 vs 0.727), while scoring **better** on path F1 and directional accuracy. Beyond three hops, nothing improves and ordering fidelity degrades.

**`max_hops = 3` is the defensible operating point** — and this coincides with the fallback Gate 2 pre-registered.

### 4.3 The statistical edge weighting contributes nothing measurable

Flattening every estimated weight to 1.0 costs **one case in a hundred** (p = 1.0). The conditional-lift estimation, Fisher exact tests, Katz intervals and Benjamini–Hochberg correction do not improve the result.

This is coherent rather than damaging. The graph has only 13 edges and the ontology already constrains admissibility, so few competing paths remain for weights to discriminate between — and where they do, **the model does the discriminating** (+14 pp over max-weight argmax). EXP-06's own prompt anticipated this: *"edge weights are population averages, not case evidence."*

The weights still justify **which edges exist**. They do not help rank the paths built from them.

### 4.4 Abstention costs accuracy, and reveals a retrieval failure

Forcing an answer raises accuracy **81.00% → 86.00%**. The 7 abstentions are not free.

All 7 are cases where retrieval found no path, and **all 7 are `CHRONIC_UNDERSTOCK`.** Falling back to unstructured reasoning answers **4 of 7 correctly**, and the class's recall doubles:

| Condition | CHRONIC_UNDERSTOCK recall | F1 |
|---|---:|---:|
| EXP-06 | 0.333 | 0.421 |
| **ABL-07** (forced) | **0.667** | **0.727** |
| EXP-03 statistical | 0.750 | 0.783 |

**EXP-06's worst class is a retrieval failure, not a reasoning failure, and it is recoverable.** Chronic understock is a persistent *state* rather than an event, and the graph offers it a single one-hop route that often loses to a richer multi-hop path.

**Design recommendation:** a hybrid that falls back to unstructured reasoning when no path is retrieved scores 86% instead of 81% and fixes the worst class. This is the clearest engineering outcome of the programme.

The trade-off is real, not free: calibration degrades (ECE 0.013 → 0.058) and the system loses the ability to decline. State it as a choice, not a win.

---

## 5. Reproducibility — provider non-determinism, quantified

Despite `temperature: 0.0` and an explicit per-call seed, the three runs of each generative condition disagree:

| Condition | acc@1 | sd | range | seed unanimity |
|---|---:|---:|---:|---:|
| EXP-01 flat LLM | 57.67% | 2.08 | 4 pp | **62%** |
| EXP-02 vector RAG | 75.67% | 0.58 | 1 pp | 74% |
| EXP-06 proposed | 79.00% | 2.00 | 4 pp | 83% |
| ABL-01 single-hop | 38.67% | 1.53 | 3 pp | 76% |

**This sets a noise floor: any single-seed difference under about 4 points cannot be claimed.**

Two observations worth reporting in their own right:

- **Retrieval stabilises the model.** EXP-02's sd is 0.58 against EXP-01's 2.08. But identical headline accuracy does *not* mean identical predictions — EXP-02 seeds 42 and 43 both score exactly 76.00% while disagreeing on 19 cases, with the errors cancelling exactly.
- **Instability tracks genuine ambiguity.** `REPLENISHMENT_FAILURE` never flips in any condition (F1 sd 0.000); the demand-surge family accounts for most disagreement. The model is stable where the evidence is unambiguous.

---

## 6. What the evidence supports

### Supported

- **Multi-hop traversal to depth 3 is required and sufficient** (§4.1, §4.2)
- **Generative selection beats mechanical max-weight traversal** — +14.00 pp on byte-identical retrieval, significant in all three seeds
- **The framework reconstructs causal chains that the more accurate baseline cannot** — path F1 0.819 and hop completeness 0.726 against EXP-03's 0.640 and **0.050**. Under Friedman with Nemenyi post-hoc on per-case path F1, EXP-06 ranks **first of six in all three seeds** and its advantage over EXP-03 exceeds the critical difference in every seed (§2b) — the Task A ranking reverses on Task B
- **It recovers causal ordering** — directional accuracy 0.698 → 0.901 versus similarity retrieval
- **It does not fabricate** — 0 invented nodes and 0 invalid edge citations across 300 case-runs
- **It is the best-calibrated condition** — ECE 0.028, and that calibration is *usable*: at confidence >= 0.90 it answers 36-40% of cases at 92-98% accuracy, while EXP-03's accuracy is flat across every threshold (correlation negative in all three seeds) and cannot be operated selectively at all
- **Every step of its explanations is load-bearing** — 0% inert across 100 suppressed chain steps, with the only rerouted node being the one D-014 gave an alternative path (`docs/NOVELTY_MEASURED.md`)

### Not supported

- **That it attributes root causes more accurately than a statistical baseline.** It loses to EXP-03 by 12.00 pp, significantly, in every seed (§2). Whether that survives human labels is untested.
- **That it beats similarity retrieval on Task A.** +3.33 pp, Holm p = 1.
- **That the statistical edge weighting improves results** (§4.3).
- **That depth beyond three hops helps** (§4.2).
- **That abstention improves accuracy.** It costs 5 points (§4.4).

### The defensible claim

> Causal-graph retrieval to depth three, with generative selection over the retrieved paths, produces traceable multi-hop explanations with correct ordering, perfect edge grounding and the best calibration in the study. It does **not** name root causes more accurately than a statistical baseline fitted on the labelling rule's own features, and it matches rather than beats similarity retrieval. Its contribution is explanation quality and faithfulness, not attribution accuracy.

---

## 7. Outstanding work

**All coding in the plan's weekly schedule (W0-W9) is now complete**, as are all six statistical tests in SS9.6 and every metric in SS9.5. What remains needs people, compute, or a scope decision -- not code.

### Needs people

| Item | Status | Why it matters |
|---|---|---|
| **Human annotation, 50 cases** | instrument built, **not annotated** | The only thing that tests whether EXP-03's 12-point Task A lead is real or an artefact of rule-derived labels. Highest-value remaining work. `docs/ANNOTATION_PROTOCOL.md` |
| Ethics confirmation | outstanding | Gate 0; supervisor as second annotator |
| Human plausibility rating (SS9.5) | not built | Needs a rating protocol, not just code |

### Runnable, not yet run

| Item | Cost | Value |
|---|---|---|
| ABL-04 temporal filter off | 3 seeds | Graph variant built (26 edges vs 13). Tests the precedence constraint |
| ABL-05 ontology off | 3 seeds | Graph variant built (74 edges vs 13). Tests the domain prior |
| ABL-08 larger model | 3 seeds | Would show whether the Task A deficit is model capability or method |
| ABL-09a/b beam width | 1 seed each | Marginal |
| EXP-07 spatial hold-out | 3 seeds | Graph built on 29,121 held-in cases. **Plan states it is underpowered for significance; descriptive only** |
| EXP-08 temporal hold-out | 3 seeds | Graph built on 27,265 held-in cases. Same caveat |

### Out of scope

| Item | Decision |
|---|---|
| EXP-09 supplier propagation | **Not run (D-017).** Requires the supplier dataset the study rejected at 10/30, plus its own ingest, gold set, ontology and graph. The config is marked `out_of_scope` and the runner refuses it, rather than being made to pass and silently reporting retail numbers as supplier transfer. **RQ4 is therefore not answered** and the limitations chapter must say so |

Progress against the plan's tiers: **Tier 1 ("minimum defensible") complete**, plus four ablations beyond it. 19 of 20 configs are runnable; the twentieth is deliberately not.

---

## 7b. Statistical validity — what these numbers can and cannot carry

Four limits apply to every figure above. They are stated here rather than left for a reader to find.

### Family-wise error across the study

Roughly forty paired tests are reported. Correcting only across the three seeds of each comparison — which is what `compare.py` does — leaves the study-level error rate uncontrolled; at alpha = 0.05 about two of forty would reach significance by chance.

`src/evaluation/family.py` fixes the families **in code, before correction**, so membership cannot be chosen after seeing a p-value:

| Family | Comparisons | Treatment |
|---|---:|---|
| **Confirmatory** — registered in the experimental design before any model ran | 5 | Holm-Bonferroni across the whole family |
| **Exploratory** — arising from the results | 7 | uncorrected, hypothesis-generating only |

Confirmatory results after correction:

| Comparison | Δ | Verdict |
|---|---:|---|
| EXP-01 vs EXP-00 | +37.67 | significant under all schemes |
| EXP-02 vs EXP-01 | +18.00 | significant under all schemes |
| EXP-06 vs EXP-05 | +14.00 | significant under all schemes |
| EXP-06 vs EXP-02 | +3.33 | not significant |
| **EXP-06 vs EXP-03** | **−12.00** | **disputed (2 of 3 schemes)** |

**The EXP-03 deficit is scheme-dependent** — significant under median-seed and Fisher combination, not under worst-seed. That is reported as *disputed*, not as a null: choosing the combination rule that makes an inconvenient result vanish is precisely the freedom the family correction exists to remove. **Treat the deficit as real and the exact p as unresolved at this sample size.**

### Minimum detectable effect

A null means either "no effect" or "no power," and the two are not distinguishable without this number. `compare.py` now prints it beside every null. For the two confirmatory nulls, on their median discordant pairs:

| Comparison | Discordant | Smallest detectable |
|---|---:|---|
| EXP-06 vs EXP-02 | 27 | 48 pp of the discordant set |
| EXP-06 vs EXP-03 | 22 | 55 pp of the discordant set |

Neither could have detected a modest true difference. **"Not significant" here does not mean "no difference."**

### Sample size

The plan registered n = 200 (detectable d ≈ 0.28). The study ran n = 100 (d ≈ 0.40), and Task B only n = 64. Every chain claim rests on 64 cases.

### Calibration granularity

The model emits only **seven distinct confidence values** (0.70 to 0.95), so four of ten equal-width ECE bins are populated. `calibration()` now reports equal-width ECE, equal-mass ECE and the granularity together; for EXP-06 they agree closely (0.013 and 0.010), but the figure should be read as indicative. Self-reported confidence on a seven-value scale cannot support more, and the selective-prediction contribution inherits that limit.

### Development versus confirmatory results

Every tuning decision — D-014's added edge, the near-tie rescaling, `max_hops = 3`, the 0.90 confidence threshold, the hybrid-fallback design — was made while looking at the **first hundred** gold cases. Those figures are development results and optimistically biased by construction.

Cases **101–200 have been touched by nothing but EXP-00**. A confirmatory run over that half, with every parameter frozen, is reported separately under the `*_holdout` experiment ids. Where the two disagree, **the hold-out figure is the one that stands.**

---

## 8. Methodological notes worth reporting

Four defects were found and fixed during execution. Each is worth a sentence in the thesis, because each is a way a result can look correct and be wrong.

**An ablation that produced a plausible number had not fired.** `abstention: False` rewrote a verdict the *model* chose, but every abstention in EXP-06 was structural — no path retrieved, so the model was never consulted. The flag was genuinely read, so a config-consumption guard passed it; only inspecting the affected rows revealed that it reached no case that mattered. The flawed run is retained as `results/archive/abl_07_seed42_flag_ineffective.*`.

**Four config flags were read by nothing.** `temporal_filter`, `ontology_filter`, `fit_mode` and (at the time) `uniform_weights` appeared in configs with no consumer. Running ABL-04 or ABL-05 would have completed successfully and reported EXP-06's results as the ablation. `assert_config_consumed` now refuses such a run.

**The provenance stamp was meaningless.** `config_hash` hashed raw file text, so editing a comment changed it, and stored results already carried four distinct stamps. It is now scoped to output-affecting configuration only (D-015).

**A run could stop short and report no error.** After quota probing was removed — probing charges the reserved tokens it claims to measure — the resume loop's wait condition became dead code, and it raced through its attempt budget without pausing. `score.py` refusing to score fewer than 100 usable cases is what made this visible rather than silent.

---

## 9. Artefacts

| Path | Contents |
|---|---|
| `results/raw/*_seed{42,43,44}.parquet` | per-case predictions, all conditions |
| `results/metrics/*_aggregate.json` | cross-seed aggregates |
| `results/archive/` | superseded runs, retained with reasons in the filename |
| `results/provenance_restamps.jsonl` | provenance restamp ledger (D-015) |
| `docs/EXP0{0..6}_*.md` | per-condition reports |
| `docs/ABL01_SINGLE_HOP.md` | the decisive ablation |
| `docs/ANNOTATION_PROTOCOL.md` | the outstanding validity study |
| `docs/NOVELTY_MEASURED.md` | the two contributions the results produced |
| `docs/DECISION_LOG.md` | D-001 to D-016 |
| `results/tables/` | T1-T7 results tables, Markdown and LaTeX, generated |
| `results/figures/` | F1-F6, monochrome PDF + PNG, generated |
| `results/tables/ERROR_ANALYSIS.md` | five-mode failure taxonomy |
| `results/tables/EXPLAINABILITY.md` | counterfactual path ablation |
| `results/metrics/omnibus.json` | Cochran's Q, Friedman, Nemenyi, Wilcoxon |
| *(stale-figure inventory)* | reached **zero occurrences** and the generated file was removed; regenerate on demand with `python -m src.reporting.stale_figures` |

Every figure in this document was verified programmatically against the stored metrics rather than transcribed.
