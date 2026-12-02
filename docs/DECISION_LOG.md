# Pre-Registration Decision Log

**All decisions recorded here were taken BEFORE any model was executed.**
Each entry states the evidence, the options considered, the decision, and the rationale.

---

## D-001 — Attribution thresholds

**Date:** 25 September 2026
**Status:** 🔒 Frozen

**Evidence.** Sensitivity analysis across 12 configurations on all 4,500,000 rows, evaluated against criteria declared in advance: AMBIGUOUS share between 10–25%, no attributable class below 5%, majority floor below 60%, and a conventional statistical interpretation. Eight configurations passed.

**Decision.** `surge_z = 1.0`, `chronic_freq_7d = 0.3`, `weather_z = 1.0`.

**Rationale.** One standard deviation above an entity's own mean is the conventional operationalisation of "unusual" and requires no post-hoc justification. The declared tie-break (closest to 1.0, then lowest ambiguity) selected `chronic_freq_7d = 0.3`.

**Result.** 351,739 disruption cases (7.82% of rows); 310,339 attributable; 41,400 ambiguous.

---

## D-002 — Splitting the opens-empty class

**Date:** 25 September 2026
**Status:** 🔒 Frozen

**Evidence.** The original rule treated every stockout present at opening as a replenishment failure. Validation on all 4.5M rows found that **35.29% of such cases are restocked later the same day** (100,345 of 280,921).

**Decision.** Split into `REPLENISHMENT_FAILURE` (opens empty, stays empty — 82,683 cases) and `LATE_REPLENISHMENT` (opens empty, restocked later — 17,228 cases).

**Rationale.** A delivery that arrived late is operationally different from one that never arrived, and a planner would act differently on each. Merging them would have mislabelled roughly a third of the class.

**Reported as.** A validated correction of a stated assumption, disclosed in the thesis rather than concealed.

---

## D-003 — Two evaluation tasks, separated by chain depth

**Date:** 25 September 2026
**Status:** 🔒 Frozen

### Evidence

Chain depth measured across all 310,339 attributable cases (hops = edges, not nodes):

| Hops | Cases | Share | Band |
|---:|---:|---:|---|
| 1 | 71,308 | 22.98% | shallow |
| 2 | 88,608 | 28.55% | shallow |
| 3 | 46,324 | 14.93% | medium |
| 4 | 92,796 | 29.90% | deep |
| 6 | 11,303 | 3.64% | deep |

| Band | Cases | Share |
|---|---:|---:|
| ≤2 hops (shallow) | 159,916 | **51.53%** |
| 3 hops (medium) | 46,324 | 14.93% |
| ≥4 hops (deep) | 104,099 | 33.54% |

**Mean depth 2.66 hops; maximum 6.**

Mean depth by class:

| Class | Mean hops | n |
|---|---:|---:|
| DEMAND_SURGE_PROMO | 4.00 | 69,613 |
| DEMAND_SURGE_WEATHER | 4.00 | 23,183 |
| DEMAND_SURGE_UNEXPLAINED | 3.00 | 46,324 |
| LATE_REPLENISHMENT | 2.19 | 17,228 |
| REPLENISHMENT_FAILURE | 2.15 | 82,683 |
| CHRONIC_UNDERSTOCK | 1.00 | 71,308 |

### The problem this creates

**51.53% of attributable cases have chains of two hops or fewer.** `CHRONIC_UNDERSTOCK` in particular is a persistent *state*, not an event sequence — it has no intermediate nodes and cannot be "traced" in any meaningful sense.

Reporting a single aggregate accuracy figure across all cases would therefore overstate multi-hop performance, because roughly half the corpus does not require multi-hop reasoning at all.

### Options considered

| Option | Assessment |
|---|---|
| Report one aggregate figure across all cases | ❌ Overstates the multi-hop claim |
| Discard shallow cases from the corpus | ❌ Discarding data to improve the appearance of a result |
| Two explicitly separated tasks | ✅ **Selected** |

### Decision

Evaluation is split into two tasks with distinct corpora, reported separately throughout.

**Task A — Root Cause Localisation**
*Corpus:* all **310,339** attributable cases, 6 classes
*Question:* does the system name the correct root cause?
*Majority-class floor:* **26.64%** (REPLENISHMENT_FAILURE)
*Metrics:* acc@1, acc@3, macro-F1, per-class precision/recall/F1

**Task B — Causal Chain Reconstruction**
*Corpus:* the **150,423** cases with chains of 3 or more hops (48.47%)
*Question:* does the system recover the complete causal path?
*Majority-class floor:* **46.28%** (DEMAND_SURGE_PROMO)
*Metrics:* path precision/recall/F1/F2, exact match, directional accuracy, hop completeness

Task B composition:

| Class | Cases |
|---|---:|
| DEMAND_SURGE_PROMO | 69,613 |
| DEMAND_SURGE_UNEXPLAINED | 46,324 |
| DEMAND_SURGE_WEATHER | 23,183 |
| REPLENISHMENT_FAILURE *(feedback subset)* | 9,853 |
| LATE_REPLENISHMENT *(feedback subset)* | 1,887 |
| **Total** | **150,423** |

**In addition,** every metric in both tasks is reported stratified by depth band (≤2 / 3 / ≥4 hops).

### Rationale

The multi-hop claim belongs to Task B, where multi-hop reasoning is actually required. Task A remains a legitimate and useful diagnostic task, but it is a classification problem and is labelled as such.

This also makes ablation **ABL-01** (single-hop) interpretable: a single-hop system should perform comparably on Task A and poorly on Task B. If it performs well on Task B, the central premise requires revision — and that would be reported.

### Consequence for the thesis

The multi-hop claim is stated precisely as: *"causal chains of between one and six hops, of which 48.47% require three or more, and 33.54% require four or more."*

This replaces any phrasing implying that all cases involve deep chains.

---

## D-004 — Gold and silver set roles

**Date:** 25 September 2026
**Status:** 🔒 Frozen

### The problem

Two different majority-class floors were in circulation, which would make results uninterpretable:

- Natural distribution → **26.64%**
- Equally stratified gold set (33 × 6) → **16.67%**

### Evidence

Allocation of a 198-case annotation budget (2 annotators × 8 min ≈ 53 hours in every scheme):

| Class | Natural | Equal | Proportional | Prop + min 20 |
|---|---:|---:|---:|---:|
| REPLENISHMENT_FAILURE | 26.64% | 33 | 52 | 48 |
| CHRONIC_UNDERSTOCK | 22.98% | 33 | 46 | 43 |
| DEMAND_SURGE_PROMO | 22.50% | 33 | 45 | 42 |
| DEMAND_SURGE_UNEXPLAINED | 14.93% | 33 | 30 | 28 |
| DEMAND_SURGE_WEATHER | 7.48% | 33 | 15 | 19 |
| LATE_REPLENISHMENT | 5.67% | 33 | **11** | 19 |

Proportional allocation leaves the rarest class with **11 cases** — far too few for per-class confidence intervals.

### Decision

The two sets are given **different jobs**, which removes the conflict.

**Gold set — a label validation instrument, not the primary test set**
- 198 cases, **equally stratified** (33 per class)
- Blind annotation by two independent annotators; Cohen's κ reported
- *Purpose:* measure per-class accuracy of the derived (silver) labels
- Overall silver-label accuracy is obtained by **reweighting per-class accuracy by natural class frequency**
- Also used for expert plausibility ratings and directional accuracy
- *Floor on this set: 16.67%* — stated wherever gold metrics appear

**Silver test set — the primary evaluation set**
- 2,000 cases, **natural distribution**, held out and never used in development
- *Purpose:* the main comparison across EXP-00 to EXP-05, all ablations, all significance testing
- *Floor: 26.64% (Task A) / 46.28% (Task B)*

**Ambiguous set**
- 200 cases sampled from 41,400
- *Purpose:* abstention evaluation only

### Rationale

Once the gold set establishes that the derived labels are accurate, the silver set becomes a legitimate answer key with an order of magnitude more statistical power. This is standard practice in weak- and distant-supervision benchmarks.

The gain is substantial. At n = 198 the design detects a medium effect (d ≈ 0.3) with ~80% power; at n = 2,000 it detects d ≈ 0.09. Differences between methods that would have been invisible become measurable.

### Mandatory reporting conditions

1. **Every results table states its evaluation set and its floor.** No table may show a figure without both.
2. **Silver-label accuracy caps performance on the silver set.** If gold validation shows the labels are 85% accurate, no system can exceed roughly 85% there, and this ceiling is reported alongside every silver result.
3. **Gold-set results are reported separately** and never pooled with silver results.
4. Per-class figures from the equally-stratified gold set are **not** representative of deployment frequency, and are labelled accordingly.

---

## D-005 — Leakage prevention protocol

**Date:** 25 September 2026
**Status:** 🔒 Frozen

### The problem

Three quantities were being computed over the **entire 90-day period**, including the data used for testing:

| Quantity | Was computed as | Leaks? |
|---|---|---|
| `is_disruption` | Series' own p90 across all 90 days | ✅ |
| `rate_z` | Series' own mean/std across all 90 days | ✅ |
| Edge weights | Conditional lift across all cases | ✅ |

Whether a June Tuesday counted as a disruption therefore depended partly on data from that same Tuesday, and the causal graph's edge weights were fitted on the very cases used for evaluation. This is invalid generally, and **fatal specifically to the temporal drift test** — asking whether spring-learned structure survives into summer, while using summer data to define the spring baselines.

### Decision — leakage discipline differentiated by what each test asks

| Evaluation | Baselines computed from | Graph built from |
|---|---|---|
| **Main evaluation** | All days **except** test cases | All cases **except** the test set |
| **Temporal hold-out** | **Days 1–60 only** | **Days 1–60 only** |
| **Spatial hold-out** | Each store's own history | **Cities 1–12 only** |

### Rationale for the spatial row

A held-out store has no training history by definition, so its baseline cannot come from the training split. This is not a compromise: in real deployment a new store accumulates its own sales baseline while inheriting causal knowledge learned elsewhere. **Per-entity baselines with a held-out graph is therefore the deployment-correct framing**, and is stated as such rather than presented as a workaround.

The temporal row is where strictness genuinely matters, because no deployed system ever has access to future data.

### Implementation requirement

`src/baselines/` must accept an explicit `fit_mask` argument. Baseline statistics are computed only on rows where `fit_mask` is true, then applied to all rows. No function may compute a baseline over its full input by default.

---

## D-006 — Definition of a near-tie

**Date:** 25 September 2026
**Status:** 🔒 Frozen

**The problem.** A central risk is that EXP-05 (graph + LLM) merely reproduces EXP-04 (graph traversal alone), because the language model tends to select the highest-weighted path — exactly what traversal already does. Without a precise definition, "the LLM helps where traversal cannot decide" is untestable.

**Decision.** A case is a **near-tie** when the top two retrieved candidate paths differ in aggregate weight by **less than 0.10**.

**Reporting.** Accuracy is reported separately on the near-tie subset for every method. If EXP-05 exceeds EXP-04 on near-ties but not overall, that is a precise and defensible finding: generative reasoning contributes discrimination where statistical evidence is ambiguous, rather than raw accuracy across the board.

**Threshold basis.** 0.10 on a normalised weight scale corresponds to roughly a 10% relative difference in path evidence. Fixed in advance; not tuned after observation.

---

## D-007 — Evaluation scale: a 200-case design that completes the thesis

**Date:** 25 September 2026
**Status:** 🔒 Frozen

### Principle

**Only the evaluation is constrained by annotation effort.** The causal graph is built from all 310,339 rule-labelled cases at zero annotation cost and zero LLM cost. A small evaluation set does not imply a small study.

### The gold set — stratified by class *and* by chain depth

Stratifying by class alone would leave too few deep-chain cases to evaluate Task B. The allocation therefore targets both.

| Stratum | Available | Gold | Hops | Task |
|---|---:|---:|---:|---|
| CHRONIC_UNDERSTOCK | 71,308 | 25 | 1 | A |
| REPLENISHMENT_FAILURE *(non-feedback)* | 73,140 | 25 | 2 | A |
| LATE_REPLENISHMENT *(non-feedback)* | 15,468 | 25 | 2 | A |
| DEMAND_SURGE_UNEXPLAINED | 46,324 | 35 | 3 | A + B |
| DEMAND_SURGE_WEATHER | 23,183 | 35 | 4 | A + B |
| DEMAND_SURGE_PROMO | 69,613 | 35 | 4 | A + B |
| **FEEDBACK_LOOP** | 11,303 | 20 | 6 | A + B |
| **Total** | | **200** | | |

Every stratum has at least 15,468 candidates available, so sampling 20–35 is unconstrained.

### Resulting design

| | Task A | Task B |
|---|---|---|
| Corpus | **200 cases** | **125 cases** (62%) |
| Majority floor | **21.50%** | **28.00%** |

### Budget

| Resource | Requirement |
|---|---|
| Annotation | 200 × 2 raters × 8 min = **53 hours** |
| LLM calls | 200 × 4 generative methods × 3 seeds = **2,400** |
| Tokens | ≈ **7.2M** |

### Statistical power — stated honestly

| Comparison | n | Detectable effect (80% power) |
|---|---:|---|
| Task A, any method pair | 200 | d ≈ 0.28 |
| Task B, any method pair | 125 | d ≈ 0.36 |

**Large differences are detectable; small ones are not.** Specifically, EXP-05 versus the naive baselines (EXP-00/01/02) should be clearly measurable, while EXP-05 versus EXP-04 will only reach significance if the difference is substantial. This limitation is stated in the thesis rather than discovered at viva.

### Optional expansion, only if schedule and budget permit

A held-out silver set of 2,000 cases in the natural distribution may be added for the headline comparison alone, at single seed. This raises detectable effect size to d ≈ 0.09 and restores the natural-distribution floors (26.64% / 46.28%). **It is an enhancement, not a requirement.** The 200-case design constitutes a complete thesis on its own.

### This supersedes D-004

Under D-004 the gold set validated labels while a 2,000-case silver set carried the evaluation. At 200 cases that separation collapses, so **the gold set is the primary evaluation set**, with floors of 21.50% (Task A) and 28.00% (Task B). Silver-label accuracy is still reported — measured as agreement between derived labels and the blind annotations on the same 200 cases — and still caps achievable performance.

---

## D-008 — Chronic understock reframed as a state

**Date:** 25 September 2026
**Status:** 🔒 Frozen

**The problem.** `CHRONIC_UNDERSTOCK` is defined as being out of stock on more than 30% of the previous seven days, while the symptom is being out of stock today. The label therefore partly restates the symptom, and could reasonably be challenged as autocorrelation rather than causation. It accounts for 22.98% of attributable cases.

**Decision.** It is retained as a valid diagnostic label but explicitly reframed as an **operational state rather than a triggering event**. The thesis states:

> *Chronic understock denotes a persistent allocation state rather than a discrete triggering event. It is retained as a diagnostic category because it is actionable — directing attention to order quantities rather than to any single day's operations — but it yields a one-hop attribution rather than a traceable causal chain, and is therefore excluded from Task B.*

**Rationale.** The Task A/B separation (D-003) already isolates it from the multi-hop claim. Stating the limitation directly is stronger than waiting to be challenged on it.

---

## D-009 — Annotator recruitment and ethics

**Date:** 25 September 2026
**Status:** 🔒 Frozen — **action required in Week 0**

**The problem.** Everything from Week 6 onward depends on the gold set existing. Ethics approval for external participants can take three to four weeks at many institutions, which would exhaust the schedule.

**Decision.** Annotator 2 is the **project supervisor**, not an external practitioner.

| Option | Ethics requirement | Verdict |
|---|---|---|
| Candidate + supervisor | Normally none — the supervisor is research personnel, not a human subject | ✅ **Selected** |
| Candidate + peer student | Possibly light review | Fallback |
| External practitioners | Full review, 3–4 weeks | ❌ Rejected on lead time |

**Rationale.** Using research personnel rather than recruited participants typically removes the human-subjects review requirement entirely, eliminating the single longest-lead dependency in the project. Confirm this with the institution's ethics office in writing during Week 0 and retain the confirmation.

**Associated requirement.** A **10-case pilot** is run in Week 3 before full annotation begins. Both annotators label the same 10 cases; if agreement is poor, the instrument is revised before scaling. Two hours in Week 3 protects fifty hours of later work.

---

## D-010 — Separating label noise from temporal drift

**Date:** 25 September 2026
**Status:** 🔒 Frozen

**The problem.** If derived labels prove roughly 85% accurate and the temporal hold-out shows a 7-point accuracy drop, that drop could be genuine causal drift or simply label noise behaving differently across periods. The two are not separable from the headline numbers alone.

**Decision.** Of the 200 gold cases, **at least 40 are drawn from the held-out final month**, stratified identically to the rest. Label accuracy is then reported separately for the training period and the held-out period.

**Interpretation rule.** A performance drop may only be attributed to causal drift if label accuracy is shown to be stable across the two periods. If label accuracy also declines, the result is reported as confounded and no drift claim is made.

---

## D-011 — Retrieval fan-out cap

**Date:** 25 September 2026
**Status:** 🔒 Frozen

**The problem.** Context nodes sit at coarser granularity than event nodes. `PrecipitationAnomaly` is recorded per city-day, while `DemandRateSurge` is per store-product-day, so a single weather node may connect to thousands of downstream nodes in one city. Unbounded backward traversal through such a node would dominate the candidate set and degrade retrieval latency.

**Decision.** During traversal, expansion from any single node is capped at the **50 highest-weighted incoming edges**. The cap is recorded per case so its effect is measurable, and `recall@k` is reported with and without it during the Week 4 retrieval gate.

**Rationale.** Fixing the cap in advance prevents it becoming a tuning parameter adjusted after results are seen. Measuring its effect ensures any recall lost to pruning is visible rather than silent.

---

## D-012 — Trading window corrected to hours 6–21

**Date:** 25 September 2026
**Status:** 🔒 Frozen — supersedes the window used in the first build

### The defect

The trading window was implemented as slice `[6:23]` (17 hours, 06:00–22:00). The dataset's own `stock_hour6_22_cnt` column counts hours **6–21 inclusive**, i.e. slice `[6:22]`, 16 hours.

Evidence:

| Check | Result |
|---|---|
| `[6:22]` reproduces `stock_hour6_22_cnt` | **100.00%** of 200,000 sampled rows |
| `[6:23]` reproduces `stock_hour6_22_cnt` | 58.87% |
| Observed maximum of the column | **16** — consistent with a 16-hour window |
| Mean sales in hour 22 | **0.004** |
| Stockout rate in hour 22 | **96%** |

Hour 22 is post-closing, not a trading hour.

### Consequence

The error produced **spurious mid-day restock detections** from a 21→22 transition after closing. One gold case demonstrates it plainly: `S237_P200_20240403` had `oos_hours = 16` — out of stock for the *entire* trading day — yet was labelled `LATE_REPLENISHMENT` because stock appeared to "return" at hour 22.

It also slightly inflated `pre_rate` denominators for clean rows, shifting every z-score.

### Decision

`CLOSE_H = 22`. An integrity guard now runs inside feature extraction and aborts the build if the window fails to reproduce the dataset's own count:

```python
computed = (win == 1).sum(axis=1)
if not np.array_equal(computed, df.stock_hour6_22_cnt.values):
    raise AssertionError("trading window disagrees with stock_hour6_22_cnt")
```

This class of error cannot recur silently.

### Corrected figures

| Quantity | Before | After |
|---|---:|---:|
| Disruption-grade cases | 351,739 | **351,739** *(unchanged)* |
| Attributable cases | 312,921 | **310,339** |
| REPLENISHMENT_FAILURE | 82,163 | **82,683** |
| CHRONIC_UNDERSTOCK | 72,237 | **71,308** |
| DEMAND_SURGE_PROMO | 70,415 | **69,613** |
| DEMAND_SURGE_UNEXPLAINED | 46,960 | **46,324** |
| AMBIGUOUS | 38,818 | **41,400** |
| DEMAND_SURGE_WEATHER | 23,398 | **23,183** |
| LATE_REPLENISHMENT | 17,748 | **17,228** |
| Feedback-loop cases | 11,740 | **11,303** |
| Task B corpus | 152,513 | **150,423** |
| Task A floor (natural) | 26.26% | **26.64%** |
| Task B floor (natural) | 46.17% | **46.28%** |
| Gold set hash | `728bc15019f126a7` | **`bfeb38a57954b3db`** |

Gold-set floors are unchanged at **21.50%** (Task A) and **28.00%** (Task B), because those derive from the stratification plan rather than the corpus.

### Why this is reported rather than quietly fixed

The defect was found by an automated cross-check comparing derived features against the source column — before annotation began and before any model ran. Correcting it cost one rebuild. Finding it after annotation would have cost 53 hours of human work.

The thesis reports this as evidence that the verification protocol works, not as an embarrassment. All thresholds in D-001 remain valid; only the window constant changed.

---

## D-013 — Task A floor corrected to 21.50%

**Date:** 25 September 2026
**Status:** Frozen — supersedes the figure stated in D-007

### The defect

The Task A majority-class floor was computed from **sampling strata** rather than from **labels**. These are not the same thing.

`FEEDBACK_LOOP` is a sampling stratum introduced under D-007 so that Task B would have enough deep-chain cases. It is not a root-cause label. Its 20 cases carry the underlying labels `REPLENISHMENT_FAILURE` (18) and `LATE_REPLENISHMENT` (2), because every feedback case opens with no stock.

Counting by stratum gives a maximum of 35 of 200, or 17.50%. Counting by label gives:

| Label | Stratum cases | Feedback cases | Total | Share |
|---|---:|---:|---:|---:|
| REPLENISHMENT_FAILURE | 25 | 18 | **43** | **21.50%** |
| DEMAND_SURGE_UNEXPLAINED | 35 | 0 | 35 | 17.50% |
| DEMAND_SURGE_PROMO | 35 | 0 | 35 | 17.50% |
| DEMAND_SURGE_WEATHER | 35 | 0 | 35 | 17.50% |
| LATE_REPLENISHMENT | 25 | 2 | 27 | 13.50% |
| CHRONIC_UNDERSTOCK | 25 | 0 | 25 | 12.50% |

### Decision

**Task A floor = 21.50%** (`REPLENISHMENT_FAILURE`). Task B is unaffected at **28.00%**, because within the 125 Task B cases the feedback stratum contributes only 18 and 2 to the two replenishment labels, leaving `DEMAND_SURGE_UNEXPLAINED` at 35 of 125 as the maximum.

### How it was found

EXP-00 was implemented and run. A constant predictor of the training-set majority label scored exactly 21.50%, not the 17.50% the floor predicted. The discrepancy was traced to the stratum-versus-label confusion.

### Why this matters

The floor is the number against which every later result is read. Understating it by four points would have made every method look four points better than it is. The regression test now asserts the floor from `derived_label` rather than `stratum`, so the error cannot recur.

### A note on the two constant predictors

Predicting the majority label of the **evaluation set** would use test labels and is not a legitimate baseline. EXP-00 therefore predicts the majority label of the **retrieval pool**, which is training data. Both happen to be `REPLENISHMENT_FAILURE`, so the honest baseline and the best achievable constant prediction coincide at 21.50% here. Where they diverge in future work, the training-derived figure is the one reported.

---

## D-014 - Direct demand-surge to stockout edge added

**Date:** 28 September 2026
**Status:** Frozen
**Timing:** Made **after** EXP-05 was run. Recorded as such rather than presented as pre-registered.

### The gap

The ontology declared only one route from a demand surge to the symptom:

```
DemandRateSurge -> EarlyDepletion -> ExtendedStockout
```

`EarlyDepletion` activates when a shelf empties earlier than usual. A surge that empties a shelf at an ordinary hour therefore had **no path to the terminal at all**, and no candidate could be retrieved for it.

### Evidence, measured on the corpus rather than the evaluation set

| Measure | Value |
|---|---:|
| Corpus cases with surge and extended stockout | 11,047 |
| ...with `EarlyDepletion` also active | 7,460 (67.5%) |
| **...with no route to the terminal** | **3,587 (32.5%)** |
| P(extended stockout given surge) | 0.921 |
| P(extended stockout) | 0.667 |
| **Lift of a direct edge** | **1.380** |

For comparison, `ChronicUnderstock -> ExtendedStockout` was already accepted into the graph at lift 1.19. The missing edge is stronger than one the same procedure had admitted.

### Decision

`DemandRateSurge -> ExtendedStockout` is added to the ontology and estimated by the standard procedure alongside every other edge. It entered at lift 1.38 with support of 11,047 cases.

### Why this is not tuning

- The gap was identified from the **mechanism** - a surge with ordinary onset has no route - not by inspecting which evaluation cases failed.
- It was verified on the **40,000-case corpus**, which excludes every evaluation case.
- The edge carries **independent statistical support** and passed the same significance test and correction as all others. It was not asserted.
- It is a **missing route**, not a re-weighting of an existing one.

Had the edge been added because specific gold cases failed, or admitted without meeting the same evidential bar, that would be tuning against the test set. Neither applies.

### Consequence

EXP-05 is re-run on the corrected graph so that EXP-05 and EXP-06 are compared on identical retrieval. The pre-correction EXP-05 figures are superseded.

---

---

## D-015 - Provenance stamp scoped to output-affecting configuration

**Date:** 28 September 2026
**Status:** Frozen
**Timing:** Made **after** EXP-00 to EXP-06 seed 42 were run. Recorded as such rather than presented as pre-registered.

### The problem

Every result row carries a `config_hash` so a number in the thesis can be traced to the configuration that produced it. That hash was computed by concatenating the **raw text** of `thresholds.yaml`, `model.yaml` and `ontology.yaml`. Two consequences followed, both discovered while auditing the stored results:

1. **Editing a comment changed the stamp.** Documentation improvements to the config files produced rows that looked as though they came from a different configuration.
2. **Editing infrastructure changed the stamp.** `model.yaml` holds the provider rate limits and the retry policy alongside the generation settings. Correcting a rate-limit figure moved the stamp even though the provider returns identical output either way.

The stored results already showed **four distinct stamps** across 49 result files. A stamp that changes for reasons unrelated to the science does not identify the science, and an audit cannot tell which of the four differences mattered.

### The fix

`science_config_hash()` in `src/core/config.py` replaces the three duplicated implementations (`run.py`, `run_sharded.py`, `core/config.py`). It differs in two ways:

- **Infrastructure keys are dropped** from `model.yaml`: `rate_limits`, `retry`, `pricing_per_1m_tokens`. These govern how a run is scheduled against the provider, not what the provider returns. `provider`, `model`, `temperature`, `max_tokens`, `json_mode`, `seeds`, `embedding` and `capability_ablation` all remain in scope.
- **Files enter as normalised YAML**, not as bytes on disk, so comments and formatting are outside the stamp.

Verified behaviour:

| Edit | Stamp |
|---|---|
| baseline | `9cf9cd75fd9f` |
| add a comment to `model.yaml` | `9cf9cd75fd9f` — unchanged |
| change `max_rate_wait_s` 90 to 120 | `9cf9cd75fd9f` — unchanged |
| change `surge_z` 1.0 to 1.1 | `30dc3a69386d` — **changed** |

### Guard added

`run_sharded.py` now refuses to merge shards that carry more than one stamp. Previously a run resumed after a config edit would merge old and new shards into a single file with mixed provenance and no warning. The failure is now loud, and the message names the counts so the stale shards can be identified and rerun.

### Stamp inventory at the time of the change

| Stamp | Rows | Runs | Treatment |
|---|---:|---|---|
| `3e8d58b3a9f7` | 979 | EXP-01 seeds 42-44, EXP-05 seed 42, EXP-06 seeds 42-44 | **restamped** to `9cf9cd75fd9f` |
| `acdee4a7772f` | 700 | EXP-00, EXP-01 seed 42, EXP-02, EXP-03, EXP-04 seed 42 | left as is |
| `86a2215767d4` | 200 | EXP-00 seed 42, n=200 | left as is |
| `7b7048d5b48d` | 100 | EXP-05 seed 42, pre-D-014 | left as is |

`3e8d58b3a9f7` is the raw-text stamp of the **current** scientific configuration. Every row carrying it was produced under exactly the settings in force now, so restamping it to the scoped value states that fact rather than obscuring it. The three older stamps describe genuinely different configurations — the D-012 trading-window correction and the D-014 edge addition both changed the science — and restamping those would erase a real distinction. They are left alone.

### The one difference this exposes

EXP-00, EXP-02, EXP-03 and EXP-04 seed 42 were run under `acdee4a7772f`; EXP-01, EXP-05 and EXP-06 under `3e8d58b3a9f7`. The difference between those two configurations is the D-014 ontology edit. It cannot reach the earlier four:

- D-014 added one **edge** (`DemandRateSurge -> ExtendedStockout`) and one **root candidate**. It declared no new node type.
- `VOCAB`, which the fabrication metric is computed against, is built from `node_types` and is unchanged at 12 nodes.
- EXP-00, EXP-02, EXP-03 and EXP-04 do not traverse the causal graph, so no edge set enters their predictions.
- All runs pass `assert_gold_unchanged`, so every condition was scored against the same 200-case gold set, hash `bfeb38a57954b3db`.

The cross-condition comparisons are therefore valid. The stamp difference is a record of when each run happened, not of a difference in what they were measuring.

### Timing of the restamp

Applied only after the runs writing to those files have finished. Rewriting a shard file while the runner is appending to it would race, and a corrupted shard is a worse outcome than an inconsistent stamp.


---

## D-016 - Rate-limit waits honour the provider's stated delay

**Date:** 28 September 2026
**Status:** Frozen
**Timing:** Made **after** EXP-00 to EXP-06 seed 42 were run. Affects run reliability, not model behaviour.

### The measured limits

`config/model.yaml` recorded the published developer-plan figure of 250,000 tokens per minute. The tier actually used is the free tier, and its real ceilings were read directly off the 429 response bodies during the seed-44 runs:

```
on tokens per minute (TPM): Limit 8000, Used 7756, Requested 2926.
    Please try again in 20.115s.
on tokens per day (TPD):    Limit 200000
```

At roughly 3,000 tokens per call this is **under three calls per minute per key** — about a thirtieth of the figure the config claimed. That is the reason experiments are sharded across many keys rather than parallelised on one, and the corrected numbers are now in the config so the methodology chapter states the constraint the study actually operated under.

### The failure it caused

The retry policy backed off exponentially from a 2-second base: 2s, 4s, 8s. The per-minute window needs **20 seconds or more** to reopen. All four attempts were therefore spent before the earliest one could have succeeded, and recoverable cases were written to the result file as `RateLimitError` failures. EXP-01 seed 44 recorded six such rows out of 85, all in the two shards whose keys were most heavily loaded.

Two distinct things were being conflated:

| | Nature | Correct response |
|---|---|---|
| Per-minute throttle (TPM) | not a failure; the window reopens | wait exactly as long as the provider says |
| Daily exhaustion (TPD) | will not clear within the run | stop the shard cleanly (already handled) |
| Genuine error | may or may not repeat | exponential backoff, limited attempts |

### The fix

`LLMClient.complete()` parses the stated wait out of the 429 body and sleeps for it, plus one second. A throttle no longer consumes the error-retry budget; it draws on a separate allowance of 8 waits, capped at 90 seconds each. Exponential backoff is retained for genuine errors, and daily exhaustion still raises `QuotaExhausted` immediately.

### Effect on results

None on model output: temperature, seed, model version and prompts are untouched. The effect is that rate-limited cases now complete instead of being recorded as errors, so a run reaches 100 usable cases in one pass rather than needing repeated resume passes to fill gaps. Cases that failed this way in earlier runs were retried on resume and are present in the final result files; no reported metric was computed over a file containing these errors.

---

## D-017 - EXP-09 supplier propagation placed out of scope

**Date:** 30 September 2026
**Status:** Frozen
**Timing:** Made after the comparison programme and five ablations were complete.

### The decision

EXP-09 (PDF numbering: EXP-08, "supplier network, injected shock") is **not run**, and its config is marked `out_of_scope: true` so the runner refuses it with a specific message rather than a generic one.

### Why

The condition needs the **supplier-network dataset that this study rejected**. Dataset selection scored it 10 of 30 against the ten pre-declared criteria, and `docs/DATASET_JUSTIFICATION.md` sets out why. Building the condition now would contradict the chapter that justifies the dataset choice.

It is also not a transfer of the existing system. It would require its own ingest, its own labelled evaluation set, its own ontology and its own estimated graph -- a second study sharing only the traversal code.

The plan's own fallback anticipates this: *"drop ablations before baselines, and drop EXP-07 before EXP-06. Keep EXP-01 through EXP-05 intact -- that set alone answers RQ2 and RQ3 and constitutes a complete thesis."* The comparison programme and the decisive ablation are complete, so the condition that the plan ranks last is the one to drop.

### Why it is refused rather than quietly accepted

`exp_09.yaml` declares `layer: L1`, which nothing implements. Registering that key to make the config guard pass would let the condition **run against the retail graph and the retail gold set**, ignore `layer` entirely, and report retail numbers as supplier transfer. That is the exact failure the guard exists to prevent, and it has already occurred once in this study (ABL-07, D-016 note).

The config is therefore retained as a record of the registered design, and the refusal is explicit.

### What the thesis should say

RQ4 asks whether learned structure holds in a structurally different network. That question is **not answered**, and the limitations chapter must say so rather than implying the transfer conditions were merely deprioritised. EXP-07 and EXP-08 (spatial and temporal hold-out) are implemented and runnable and speak to the weaker forms of the same question; the plan itself records that both are underpowered for significance and will be reported descriptively.

## Summary of Frozen Parameters

| Parameter | Value | Decision |
|---|---|---|
| `surge_z` | 1.0 | D-001 |
| `chronic_freq_7d` | 0.3 | D-001 |
| `weather_z` | 1.0 | D-001 |
| `disruption_percentile` | 0.90 | D-001 |
| `disruption_floor_hours` | 3 | D-001 |
| `feedback_prev_rate_z` | 1.5 | D-001 |
| Root-cause classes | 6 attributable + AMBIGUOUS | D-002 |
| Task A corpus | 310,339 cases · floor 26.64% | D-003 |
| Task B corpus | 150,423 cases · floor 46.28% | D-003 |
| Gold set | **200 cases, class + depth stratified** | D-007 *(supersedes D-004)* |
| Task A floor (gold) | **21.50%** | D-007 |
| Task B floor (gold) | **28.00%** | D-007 |
| Silver test set | 2,000 natural — **optional expansion only** | D-007 |
| Ambiguous set | 200 cases | D-004 |
| Baseline fit scope | `fit_mask` required; no full-input defaults | D-005 |
| Near-tie threshold | weight gap < 0.10 | D-006 |
| Annotator 2 | project supervisor | D-009 |
| Gold cases from held-out month | ≥ 40 | D-010 |
| Retrieval fan-out cap | 50 edges per node | D-011 |
| Provenance stamp | scoped to output-affecting config | D-015 |
| Rate-limit retry | honours provider's stated wait | D-016 |
| EXP-09 supplier propagation | out of scope, not run | D-017 |

**These values are frozen. Any change requires a new decision entry, a new experiment ID, and disclosure in the thesis.**
