# GenAI-Based Multi-Hop Root Cause Analysis for Supply Chain Disruptions

## Deriving Ground Truth and Evidence-Grounded Explanations for Retail Stockout Diagnosis

**Thesis chapters 1, 3, 4, 5 and 6**

---

### Note on provenance of every figure in these chapters

Every quantitative statement below was read from a stored artefact in the project repository and verified programmatically at the time of writing. Nothing is recalled from notes.

| Source | Location | What it supplies |
|---|---|---|
| Per-seed metrics | `results/metrics/<exp>_seed<n>.json` | all per-condition figures |
| Cross-seed aggregates | `results/metrics/<exp>_aggregate.json` | means, standard deviations, ranges |
| Family-wise correction | `results/metrics/family_corrected.json` | confirmatory and exploratory verdicts |
| Omnibus tests | `results/metrics/omnibus.json` | Cochran's Q, Friedman, Nemenyi |
| Selective prediction | `results/metrics/selective.json` | risk–coverage, AURC |
| Error taxonomy | `results/tables/ERROR_ANALYSIS.md` | failure-mode partition |
| Counterfactual ablation | `results/tables/EXPLAINABILITY.md` | necessity classification |
| Causal graph | `data/processed/causal_graph.json` | edges, lifts, confidence intervals, activation cuts |
| Frozen evaluation set | `data/processed/gold_200.parquet` (`bfeb38a57954b3db`) | case composition |
| Pre-registered thresholds | `config/thresholds.yaml` (frozen 25 Sept 2026) | every threshold and its justification |
| Declared ontology | `config/ontology.yaml` | node types, permitted and forbidden edges |
| Decision record | `docs/DECISION_LOG.md` | D-001 to D-017 |

Figures labelled **F1**–**F7** are in `results/figures/` as both vector PDF and PNG. Tables labelled **T1**–**T7** are in `results/tables/` as both Markdown and LaTeX.

### Notation used throughout

| Symbol | Meaning |
|---|---|
| *C* | the set of evaluated cases |
| *y*, *ŷ* | the derived (gold) label and the predicted label |
| *G*, *P* | the gold causal chain and the predicted causal chain, as ordered node sequences |
| *L* | the set of six root-cause classes |
| *k* | the number of conditions in an omnibus test; also the rank in acc@*k* |
| **acc@1** | top-1 root-cause accuracy (Task A headline) |
| **path F1** | harmonic mean of chain node precision and recall (Task B headline) |
| **hop** | hop completeness — the share of gold intermediate nodes recovered |
| **dir** | directional accuracy — the share of adjacent predicted pairs in correct causal order |
| **ECE** | expected calibration error |
| pp | percentage points |

---

# Chapter 1 — Introduction

## 1.1 Background

### 1.1.1 A failure that is recorded precisely and explained not at all

A retail supply chain fails visibly and is explained invisibly. When a store runs out of a fresh product, the failure is recorded with considerable precision: the shelf shows available at nine in the morning and empty by one in the afternoon, and the operational record contains the hour at which that changed, how many units moved before it changed, what the weather was, and whether a promotion was running.

What the record does not contain is the reason.

The delivery may never have arrived. It may have arrived late. It may have arrived in full and been overwhelmed by demand the forecast did not anticipate. It may have been sized correctly for an ordinary day that turned out not to be ordinary, because it rained. It may have been sized wrongly for weeks, and this particular day is simply the one somebody noticed.

Each of these has a different remedy, and the remedies belong to different teams:

| Cause | Remedy | Owner |
|---|---|---|
| Delivery failed | carrier escalation, backup routing | logistics |
| Delivery late | schedule adjustment, dock sequencing | distribution scheduling |
| Demand surge, weather-driven | weather-aware forecast features | demand planning |
| Demand surge, promotion-driven | promotional uplift model | trade planning |
| Chronic under-allocation | safety-stock and parameter review | inventory planning |
| Surge with no identified driver | investigation, not automation | category management |

Routing a case to the wrong owner costs both the intervention and the delay before the right one is attempted. In fresh grocery, where the product is perishable and the replenishment cycle is daily, that delay is measured in lost sales that cannot be recovered later.

### 1.1.2 Contemporary monitoring reports the symptom and stops

Commercial supply chain monitoring is organised around detection. Dashboards count stockouts, rank stores by frequency, trend the totals week over week, and raise alerts when a threshold is crossed. All of this answers *that* a disruption occurred. The diagnosis — *why* — is left to a human analyst who opens the hourly record and infers the cause.

That inference is not intellectually difficult for an experienced planner. It does not, however, scale. A chain of nine hundred stores carrying eight hundred products generates more disruption events in a single week than a planning team can read in a month. The practical consequence is not that diagnosis is done badly; it is that for the overwhelming majority of events it is not done at all. Events are counted, aggregated, and acted on at the level of the aggregate — "stockouts are up 6% in the northern region" — which is precisely the level at which the actionable cause has been averaged away.

### 1.1.3 The inference has a multi-step structure, and that structure is the answer

The inference a planner performs has a shape worth naming explicitly, because it is the shape this thesis builds a system around.

The actionable cause is usually several steps removed from the visible symptom, and each intermediate step looks unremarkable in isolation. Rain raises demand. Raised demand empties the shelf earlier than usual. An early depletion becomes an extended stockout. An extended stockout suppresses the recorded sales figure, because nobody can buy what is not there. A suppressed sales figure feeds a forecast that is consequently too low. A forecast that is too low produces an under-sized order. An under-sized order means the store opens empty the next morning — and the symptom recurs, now from a cause that is two days old.

No single step in that chain is surprising. The chain as a whole is the explanation. More importantly, it is the chain, and not the label at its head, that tells a planner what to change: a diagnosis of "demand surge" suggests nothing actionable, whereas the chain above identifies the censored-demand feedback as the leverage point and the forecasting parameters as the thing to fix.

This structure is not hypothesised. In the dataset used here it is present and countable: **11,303 cases** across 9,176 store–product series, 875 stores and all 18 cities exhibit the full six-hop feedback loop, averaging 15.29 hours without stock. The phenomenon is also documented in the dataset's own design rationale, which was built partly to support research into demand censoring.

### 1.1.4 Generative models make the output tractable and the verification urgent

Large language models have made the generative half of this problem tractable in a way it was not five years ago. They produce fluent causal narratives from operational data without task-specific training, they handle the heterogeneous and partly textual nature of supply chain evidence naturally, and they express the result in language a planner can act on rather than as a class index.

They also fabricate. A model asked why a shelf emptied will supply a plausible reason whether or not the record supports one, and fluency makes the fabrication harder, not easier, for a reader to detect. There is a substantial and credible line of criticism holding that language models reproduce the *surface form* of causal reasoning — the vocabulary of because and therefore — without the underlying inference, and that evaluations which reward plausibility cannot distinguish the two.

The design position taken in this thesis is to **assume that criticism is correct and engineer around it**. The language model is never asked to discover a causal relationship. Causal structure comes from a statistically estimated graph built under temporal and ontological constraint. The model is given three jobs and no others: rank the candidate chains the graph retrieved, explain the one it chooses in business language, and decline when none is supported. Every assertion must cite a specific edge identifier from a supplied table, and every citation is machine-checked against the graph.

### 1.1.5 The obstacle that has limited research in this area

There is a second difficulty, and it is the one that explains why the literature on supply chain root-cause analysis is thin relative to the problem's commercial importance.

Evaluating a system that produces causal chains requires knowing what the correct chain was. Nobody records it. Root causes are not logged in enterprise systems; they are reconstructed after the fact, inconsistently, by individuals, usually in an email thread, and usually not at all. Where academic work in this area exists, it is evaluated on proprietary data with bespoke labels created for that study alone, which makes cross-study comparison impossible in principle rather than merely inconvenient.

Building the benchmark by hand is the obvious remedy and is prohibitive at any useful scale. Annotating a single case properly means reading twenty-four hourly observations, comparing them against that series' own history, checking the weather and promotional context, and deciding among six candidate explanations. At a realistic five minutes per case, a thousand cases is eighty-three hours of expert time, and a thousand cases is still too few to estimate a causal graph from.

This thesis addresses both difficulties together, and the order matters: **the benchmark problem is solved first, because without it no claim about the method could be evaluated.** Root-cause labels are derived from the temporal signature of failure itself, at a scale of 310,339 cases and zero annotation cost, and the diagnostic framework is then built and evaluated against them.

## 1.2 Problem Statement

Supply chain monitoring systems identify **that** a disruption occurred but not **why**. The actionable root cause is typically several causal steps removed from the observed symptom, and existing approaches address neither the multi-step structure of the required inference nor the absence of ground truth against which such inference could be evaluated.

Three specific gaps follow, and the thesis is organised around closing them.

### Gap 1 — There is no shared benchmark, and manual annotation cannot create one

Root-cause analysis in supply chains is evaluated on private data with labels created for the individual study. Two consequences follow. First, results cannot be compared across studies, so the field cannot accumulate: a reported accuracy figure is uninterpretable without the labelling scheme that produced it. Second, because annotation is the binding constraint, evaluation sets are small, which means reported differences are frequently within the noise the study has not measured.

No published method derives root-cause labels for supply chain disruptions from operational records in a way another researcher could reproduce from a public dataset.

### Gap 2 — Diagnosis is treated as classification, which discards the actionable content

Where automated root-cause analysis for supply chains exists, it assigns a single label to an event. A label answers *what* and not *through what*.

This is not a stylistic preference. The intermediate steps are what identify which process failed and therefore which team should act, and they are also what allow a planner to disagree productively: a chain can be inspected and rejected at a specific step, whereas a label can only be accepted or rejected whole. A system that returns "demand surge" has not told a planner anything they can act on; a system that returns the six-hop censored-demand loop has told them to look at the forecast parameters.

A further consequence, demonstrated empirically in Chapter 5, is that **label accuracy and chain quality are close to independent**. The condition in this study that names root causes most accurately recovers almost none of the intermediate structure. Optimising a system for label accuracy therefore does not deliver chain quality as a side effect, and a literature that measures only the first cannot notice this.

### Gap 3 — Generated explanations are evaluated on plausibility, not verified

Systems that produce natural-language causal accounts are typically evaluated by asking whether a reader finds the explanation convincing, or by comparing it against a reference text with a similarity metric.

Plausibility is not correctness, and a fluent fabrication scores well on it. Whether each individual assertion corresponds to evidence that actually exists is rarely measured at all; nor, more subtly, is whether each step of the explanation does any *work* — an explanation can be entirely truthful and still padded with steps that could be removed without changing the conclusion, which makes it look more reasoned than it is.

### Statement of the problem

**How to derive a reproducible root-cause benchmark from operational retail data, and how to build and evaluate a generative framework that reconstructs multi-step causal chains over that benchmark with explanations whose every claim can be verified and whose every step can be shown to be necessary.**

## 1.3 Research Questions

Four questions were registered in `docs/THESIS_FRAMEWORK.md` before any model was executed. They are reproduced here in their registered form; the sub-questions indicate how each is operationalised.

### RQ1 — Ground truth and graph construction

> To what extent can root-cause labels and multi-step causal chains for retail stockouts be derived directly from operational records using the temporal characteristics of failure, and how closely do these derived labels agree with independent expert judgement?

- **RQ1a** Can a deterministic rule over measured quantities partition disruption events into causally distinct classes at scale, with no class degenerate and an interpretable residual?
- **RQ1b** Does a causal graph estimated from the derived corpus, under temporal and ontological constraint, retrieve the correct root cause often enough for diagnosis to be possible at all?
- **RQ1c** Do the derived labels agree with the judgement of a human expert who is shown the record but not the rule's inputs?

### RQ2 — Multi-hop reasoning performance

> Does multi-hop reasoning over a temporally and statistically constrained causal knowledge graph identify root causes and reconstruct causal chains more accurately than a majority-class baseline, an unstructured language model, similarity-based retrieval, statistical association alone, and graph traversal without generative reasoning?

- **RQ2a** Is the proposed framework better than each of the five comparison conditions on root-cause localisation?
- **RQ2b** Is it better on chain reconstruction, measured by node overlap, exact match, causal ordering and hop completeness?
- **RQ2c** Is multi-hop search *necessary*, and at what depth does it saturate?
- **RQ2d** Which individual components of the framework contribute measurably, and which do not?

### RQ3 — Explanation faithfulness and self-assessment

> To what degree are generated explanations grounded in verifiable graph evidence rather than fabricated, is stated confidence calibrated against actual accuracy, and does the system correctly withhold judgement on cases that cannot be attributed to an identifiable cause?

- **RQ3a** What proportion of cited evidence exists in the graph, and are any nodes invented?
- **RQ3b** Is every step of a produced chain necessary to the conclusion, or are some decorative?
- **RQ3c** Is stated confidence calibrated, and is it informative enough to gate a deployment decision?
- **RQ3d** What does the ability to abstain cost, and on which cases does it fire?

### RQ4 — Transferability of learned causal structure

> Does causal structure learned from one set of retail locations and one time period remain valid when applied to locations and periods excluded from construction, and which components require adaptation when applied to a structurally different supply chain network?

- **RQ4a** Does a graph built on twelve of eighteen cities transfer to the six withheld?
- **RQ4b** Does a graph built on the first sixty days transfer to the last thirty?
- **RQ4c** Does the framework's advantage survive on evaluation cases for which no parameter was tuned?
- **RQ4d** What would adaptation to a structurally different network require?

## 1.4 Aim and Objectives

### Aim

To develop and empirically evaluate a generative-AI framework that reconstructs multi-step causal chains underlying retail supply chain disruptions, produces explanations grounded in verifiable evidence, and withholds judgement where evidence is insufficient — supported by a reproducible benchmark derived from operational data rather than manual annotation.

### Objectives

Each objective is stated with the deliverable it produces and the criterion by which it was judged complete.

**Objective 1 — Derive a labelled benchmark without manual annotation.** *(RQ1a, RQ1c)*
Develop and validate a method for deriving root-cause labels from the temporal characteristics of stockout events; produce a labelled corpus at a scale unattainable through manual annotation; and validate a stratified sample against blind expert annotation with reported inter-rater agreement.
*Deliverable:* a labelling rule with pre-registered thresholds, a labelled corpus, and a frozen hash-verified evaluation set.
*Criterion:* no attributable class below 5% of the corpus, an interpretable residual between 10% and 25%, and a majority-class floor below 60%.

**Objective 2 — Construct a constrained causal graph.** *(RQ1b)*
Construct a causal knowledge graph in which candidate relationships are filtered by temporal precedence, restricted by a declared domain ontology, and weighted by statistical association with correction for multiple comparisons.
*Deliverable:* a published ontology, an estimated graph with per-edge effect size, confidence interval, adjusted p-value and support count.
*Criterion:* retrieval recall at ten above 0.80, reported both with and without the fan-out cap so an engineering ceiling can be distinguished from an ontological one.

**Objective 3 — Build retrieval and a constrained generative layer.** *(RQ2a, RQ2b, RQ3a)*
Develop a retrieval engine enumerating candidate causal paths backwards from an observed symptom, and a generative layer restricted to ranking, explanation and abstention, in which every claim cites a verifiable graph edge.
*Deliverable:* a beam-search traversal with cycle guard and fan-out cap; a prompt contract with a fixed output schema; an automatic grounding verifier.
*Criterion:* zero invented nodes and zero invalid edge citations, with any violation recorded as a prediction error rather than a crash so that fabrication stays measurable.

**Objective 4 — Evaluate against ablated comparison conditions.** *(RQ2a–RQ2d)*
Evaluate against comparison conditions that each remove one component, and conduct ablation studies determining whether chain depth, temporal filtering, ontological constraint and statistical weighting each contribute measurably.
*Deliverable:* seven conditions and five ablations on an identical frozen case set, with paired statistics and family-wise correction.
*Criterion:* every comparison paired, every null accompanied by its minimum detectable effect, and family membership fixed in code before correction.

**Objective 5 — Measure faithfulness, calibration and transfer.** *(RQ3a–RQ3d, RQ4a, RQ4b)*
Measure explanation grounding, confidence calibration and abstention behaviour, and evaluate transfer to unseen locations and an unseen time period, reporting limitations explicitly.
*Deliverable:* grounding rate, counterfactual necessity classification, calibration under two binning schemes, risk–coverage curves, spatial and temporal hold-out graphs.
*Criterion:* claims stated at the strength the evidence supports and no stronger, with the abstention trade-off quantified rather than asserted as a virtue.

**Objective 6 — Establish reproducibility.** *(all RQs)*
Pre-register design decisions before any model is run; quantify run-to-run variability of the generative components; and confirm headline findings on a held-out half of the evaluation set for which no parameter was tuned.
*Deliverable:* frozen threshold file, decision log, three-seed replication, and a confirmatory re-run on the reserved half.
*Criterion:* a stated noise floor below which no single-seed difference is claimed, and confirmatory figures reported in preference to development figures wherever the two disagree.

## 1.5 Significance of the Study

### 1.5.1 For supply chain practice

The framework converts a symptom report into a traceable causal chain with a verifiable evidence trail. Because the chain names intermediate steps, it routes a case to a process owner rather than to a queue: a chain terminating in `ReplenishmentFailure` belongs to carrier management, one terminating in `UnderstatedForecast` belongs to demand planning, and one terminating in `ChronicUnderstock` belongs to inventory parameter review. A label alone supports none of these routings.

The study also quantifies two things practitioners need and rarely receive. The first is **how far the system's stated confidence can be trusted**, reported as a risk–coverage curve rather than a single calibration number, with an explicit operating point: at confidence ≥ 0.90 the framework answers 36–40% of cases at 92–98% accuracy. The second is **what the ability to decline costs** — disabling abstention raises headline accuracy by 3.67 pp, which means abstention is a trade-off to be priced rather than a feature to be advertised.

Finally, the study reports, as a practical recommendation, a hybrid design that is better than the one proposed: falling back to unstructured reasoning when retrieval finds no path scores 82.67% rather than 79.00% and doubles the recall of the worst-performing class.

### 1.5.2 For research methodology

The label-derivation method makes a benchmark reproducible from a public dataset, allowing independent comparison where previously each study used its own private ground truth. The evaluation set is frozen, hash-verified, and accompanied by an automated test that fails if the file changes, so a later researcher can confirm they are measuring on the same cases.

Three of the study's methodological contributions generalise beyond this domain:

- a **diagnostic for detecting when a derived-label benchmark rewards rule recovery** rather than reasoning, which applies to any benchmark whose labels come from a rule;
- a **protocol for reporting language-model results with a measured non-determinism floor**, which applies to any study reporting model results on a fixed benchmark; and
- a **test of whether each step of a generated explanation is necessary** rather than merely plausible, which applies to any system producing structured explanations over a graph.

### 1.5.3 For the evaluation of generative systems

The study demonstrates that a generative system can be held to **per-claim verification** rather than overall plausibility, and — more importantly — that doing so changes the conclusions that are drawn. Under per-claim verification the framework's strongest results are its faithfulness results, which a plausibility-based evaluation would not have distinguished from its competitors at all.

It also demonstrates the value of reporting null results honestly. Two components of the proposed design were found to contribute nothing measurable: the statistically estimated edge weights, and search depth beyond three hops. Both were pre-committed to be reported whichever way they fell. A practitioner building such a system needs exactly this information, and a literature that reports only successes cannot supply it.

### 1.5.4 For the institution and the candidate

The study is conducted under a pre-registration discipline unusual for an MSc project: thresholds frozen with a date and a justification before any model call, a decision log recording seventeen numbered decisions with their evidence, a stated commitment to report an unfavourable headline result without tuning toward a favourable one, and a reserved half of the evaluation set opened only once. That discipline was tested — the proposed framework does not beat the statistical baseline on root-cause accuracy — and honoured.

## 1.6 Scope of the Study

### 1.6.1 In scope

| Dimension | Scope |
|---|---|
| Disruption type | retail stockouts at store–product–day granularity, from hourly availability and sales records |
| Data | one primary dataset: FreshRetailNet-50K — 4,500,000 rows, ~108M hourly observations, 18 cities, 898 stores, 865 products, 90 days |
| Label space | six declared root-cause classes plus an `AMBIGUOUS` residual, derived from temporal characteristics |
| Causal structure | chains of up to five retrieved hops (gold chains up to six) over a declared ontology of 12 node types and 13 estimated edges |
| Tasks | Task A root-cause localisation (all cases); Task B chain reconstruction (cases with ≥ 3 gold hops) |
| Conditions | 7 comparison conditions, 5 ablations; generative conditions replicated at 3 seeds |
| Analysis | faithfulness, counterfactual necessity, calibration, abstention, selective prediction, failure taxonomy |
| Transfer | spatial hold-out (12 of 18 cities), temporal hold-out (days 1–60), and a reserved confirmatory half of the evaluation set |

### 1.6.2 Out of scope, with reasons

**Corrective action recommendation.** The framework diagnoses; it does not prescribe interventions or estimate their effect. Recommending an action requires a model of intervention effect that this data cannot support, since the data is observational and contains no recorded interventions to learn from.

**Agentic or autonomous operation.** No component takes an action in an external system. This is a design position, not an omission: the explicit purpose of the abstention mechanism is to route low-evidence cases to a person, which an autonomous agent would defeat.

**Multi-tier supplier network propagation.** Registered as EXP-09 and deliberately not run, recorded as decision D-017. It requires a dataset this study rejected on stated criteria — the available supplier-network data records 17,474 edges but no hour-by-hour symptom, so the stockout itself would have to be inferred before any cause could be attributed to it — plus its own labelling rule, its own ontology and its own graph. That is a second study, not a transfer of this one. **RQ4 is consequently answered in its spatial and temporal forms only**, and this is stated as a limitation rather than deferred silently to future work.

**Real-time deployment.** Throughput and latency are measured and reported (mean 21.5 s per case for the proposed framework, against effectively zero for the deterministic conditions) but no production integration is attempted and no claim about production throughput is made.

**Causal identification in the formal sense.** Edges are constrained by temporal precedence, restricted by a declared ontology, and weighted by conditional lift with Fisher exact tests and Benjamini–Hochberg correction. This reduces spurious structure substantially; it is **not** an identification strategy, no interventional claim is made, and the word "causal" throughout refers to constrained association consistent with a declared domain prior.

**Model-independence.** All generative results use a single model (`openai/gpt-oss-20b`) through a single provider. The capability ablation that would test model dependence is implemented and unrun.

## 1.7 Novelty of the Study

Ten contributions are claimed. The first four were designed in advance and appear in the research proposal. The remaining six emerged from conducting the study and are reported as findings, with the evidence that supports each and the limit beyond which it does not hold.

### 1. Root-cause labels derived from failure timing rather than annotation

Stockout onset hour is bimodal: **7.8%** of events begin at store opening and **28.5%** between the sixteenth and eighteenth hour, with a mid-day band of 38.7% between them. The two peaks mean structurally different things. A shelf empty at opening cannot have been emptied by that day's trading, because no trading had happened; a shelf that empties mid-afternoon after unusually fast selling was consumed by demand.

This single observation, combined with five further measured quantities — out-of-stock duration, the series' own typical selling rate, normalised precipitation, seven-day stockout frequency, and the previous day's stockout hours — yields six root-cause classes over **310,339 labelled cases**, at zero annotation cost.

*Evidence:* `config/thresholds.yaml`, class distribution measured on all 351,739 disruption cases.
*Limit:* agreement with human expert judgement is not yet measured; the instrument is built and the study unrun. Until it is, the labels are internally consistent and externally unvalidated.

### 2. Diagnosis as chain reconstruction rather than classification

The framework returns the ordered sequence of states linking cause to symptom, and that sequence is evaluated in its own right by six metrics — path precision, recall, F1, F2, exact match, directional accuracy and hop completeness — rather than by a single accuracy figure on the label.

The study then demonstrates why this matters: label accuracy and chain quality are close to orthogonal. The condition that names root causes most accurately (EXP-03, 91.00%) recovers **5%** of gold intermediate nodes; the proposed framework (79.00%) recovers **73%** on development data and **82%** on the confirmatory half. **Figure F1** plots the two measures against each other and shows that no condition in the study leads on both.

*Evidence:* §5.2 master table; F1.
*Limit:* gold chains are templates — four distinct chains cover all 64 development Task B cases — so Task B is conditional on Task A rather than independent of it. §5.1.2 quantifies the dependence and narrows the claim accordingly.

### 3. Per-claim verification instead of plausibility rating

Every assertion the model makes must cite a specific edge identifier from a table supplied in the prompt, and every citation is checked against the graph automatically. A citation that does not resolve, or a node outside the declared twelve-type vocabulary, is recorded as a prediction error rather than raising an exception, so that fabrication remains measurable rather than becoming a crash.

Across **300 case-runs** of the proposed framework (100 cases × 3 seeds), the count of invented nodes was **zero** and the count of invalid edge citations was **zero**; grounding rate 1.000 in every seed.

*Evidence:* `results/metrics/exp_06_seed{42,43,44}.json`, faithfulness block.
*Limit:* grounding verifies that cited evidence exists, not that the citation is the *right* evidence for this case. Necessity (contribution 6) addresses the complementary question.

### 4. Principled abstention with a measured cost

The system may return `insufficient_evidence` rather than selecting the least bad option, and the prompt instructs it to do so. The study measures what this costs instead of presenting it as a free virtue.

Disabling abstention **raises** Task A accuracy from 79.00% to **82.67%** (+3.67 pp), because the seven cases per seed on which the framework declines are not randomly distributed: all seven are cases where retrieval found no path at all, and **all seven belong to a single class**, `CHRONIC_UNDERSTOCK`.

*Evidence:* ABL-07, three seeds; §5.10.4.
*Limit:* the evaluation set contains no `AMBIGUOUS` cases by construction, so abstention precision is zero by definition and recall undefined. The figures become informative only against the reserved 41,400-case ambiguous set, which is not run here.

### 5. A diagnostic for derived-label circularity

A benchmark whose labels come from a deterministic rule systematically favours any method fitted on that rule's features, and the degree of that advantage is normally invisible. This study makes it measurable.

A conditional-lift estimator is fitted on the labelling rule's own six quantities, binned at **the rule's own thresholds**. It scores **100.00%**, which establishes the tautology ceiling arithmetically. The same estimator with boundaries learned from a training corpus instead scores **91.00%** — which locates that legitimate baseline on the same continuum rather than in a different category.

The instrument is registered in the experimental design as a **diagnostic and never as a baseline**, and the circularity risk was predicted in writing before the framework was built: *"Graph nodes carry derived quantities → Task A becomes tautological; only Task B and faithfulness carry meaning."*

*Evidence:* EXP-04 at 100.00%, EXP-03 at 91.00%; §5.1.1.
*Limit:* the diagnostic bounds the ceiling; it does not partition a given method's score into rule-recovery and reasoning components. Only the human annotation study can do that.

### 6. Counterfactual necessity as an explanation metric

Explainability work overwhelmingly evaluates plausibility. This study tests **necessity**: each non-terminal step of a produced chain is suppressed — removed from the activated node set so no path may use it — and retrieval is re-run, with three possible outcomes. CRITICAL: no path survives or the root changes. REROUTED: a different path reaches the same root. INERT: same path, same root, the step did no work.

Across 44 correctly answered cases and **100 suppressed steps**: **85% critical, 15% rerouted, 0% inert.** No step in any explanation was decorative.

The structure of the 15% is as informative as the 85%. **Every rerouted step is `EarlyDepletion`, all fifteen of them** — because a direct edge added during graph construction (recorded as decision D-014) gives demand surges a second route to the symptom. The instrument recovered a design decision from the data without being told about it, which is the strongest available evidence that it measures what it claims to. A depth gradient follows: roots 100% critical, position one 87.2%, position two 41.2%.

*Evidence:* `results/tables/EXPLAINABILITY.md`.
*Limit:* necessity is measured with respect to *this* graph; a richer ontology could reroute around a step now classified critical. Only correctly answered cases are tested, and the test is a retrieval counterfactual — it does not ask whether the model would have chosen differently.

### 7. Provider non-determinism quantified at temperature zero

With `temperature: 0.0` and an explicit per-call seed, three runs of the same condition on the same cases agree on only **62–83%** of cases depending on condition, and accuracy ranges over up to 4 pp.

This establishes a **noise floor of approximately four percentage points**, below which no single-seed difference can be claimed, and it is applied throughout Chapter 5. It also yields two reportable findings in their own right: **retrieval stabilises the model** (standard deviation falls from 2.08 for the unstructured condition to 0.58 for retrieval), and **identical headline accuracy does not mean identical predictions** — EXP-02 seeds 42 and 43 both score exactly 76.00% while disagreeing on 19 cases, the errors cancelling exactly.

*Evidence:* `*_aggregate.json`; §5.12; F6.
*Limit:* measured for one provider and one model. The mechanism (batching, kernel non-determinism, or server-side sampling) is not isolated.

### 8. Component decomposition that includes null results

Five ablations decompose the framework's performance by component:

| Component | Contribution |
|---|---|
| Multi-hop graph structure | **+40.33 pp** (significant in every seed) |
| Generative selection over identical retrieval | **+14.00 pp** (significant in every seed) |
| Search depth beyond three hops | **+2.33 pp** (not significant under any scheme) |
| Statistically estimated edge weights | **+0.00 pp** (not significant under any scheme) |
| Abstention | **−3.67 pp** (not significant; a cost, not a gain) |

Two components of the proposed design do not earn their place, and the study reports this. The weighting result is explained rather than excused: the graph has 13 edges and the ontology already constrains admissibility, so few competing paths remain for weights to discriminate between, and where they do, **the model does the discriminating** — the near-tie subset of 40 cases is answered at 82.5% by the framework and 0% by maximum-weight traversal.

*Evidence:* ABL-01/02/03/06/07 at three seeds; `family_corrected.json`.
*Limit:* exploratory family, reported uncorrected. The depth and weighting nulls are specific to a 13-edge graph and may not hold for a richer ontology.

### 9. Confirmation on an untouched half of the benchmark

Every tuning decision in the study was made while observing the first hundred evaluation cases. The second hundred were reserved and touched by nothing but the majority-class baseline. The headline comparison was then re-run there with every parameter frozen.

The result is an asymmetry that no amount of tuning could have produced deliberately:

| | Development | Confirmatory |
|---|---|---|
| Task A, framework vs retrieval | +3.33 pp (n.s.) | **+0.00 pp**, 13 fixes / 13 breaks, p = 1 |
| Task B path F1 | +0.044, p = 0.155 (n.s.) | **+0.109, p = 0.0017** |
| Task B directional accuracy | +0.172, p = 0.0116 | **+0.361, p = 2.7 × 10⁻⁶** (1.000 vs 0.639) |
| Task B hop completeness | 0.726 vs 0.727 (tied) | **0.821 vs 0.711** |

The Task A advantage was noise and the claim is withdrawn. The Task B advantage roughly **doubled** on data nothing was tuned for. Effects that survive or grow on held-out data are not artefacts of tuning.

*Evidence:* `exp_06_holdout_seed42.json`, `exp_02_holdout_seed42.json`; §5.13.
*Limit:* one seed on the confirmatory half, 61 Task B cases. The direction and magnitude are clear; the precision is not.

### 10. Selective prediction for causal diagnosis

Triage, not full automation, is the realistic deployment mode for a diagnostic system: a planner wants confident cases routed automatically and the rest sent to a person. The study therefore reports accuracy against coverage rather than accuracy alone, with the covered subset chosen by the framework and every baseline re-scored on that same subset so the comparison stays paired at every threshold.

The framework answers **36–40% of cases at 92–98% accuracy** at confidence ≥ 0.90, exceeding the more accurate statistical baseline on that subset in all three seeds. More importantly, the baseline's **risk–coverage curve is flat** — its correlation between threshold and accuracy is negative in all three seeds — so it cannot be operated selectively at any threshold, however accurate it is overall.

*Evidence:* `results/metrics/selective.json`; F7.
*Limit:* the crossover is not significant (9 fixes, 5 breaks, p = 0.424), confidence is self-reported rather than a learned estimator, and part of the effect is case difficulty rather than self-knowledge — the unstructured condition shows the steepest threshold–accuracy correlation of any condition on the same subsets. §5.11.4 states the defensible claim precisely and the overstated version that does not survive scrutiny.

## 1.8 Structure of the Thesis

| Chapter | Content |
|---|---|
| 1 | Introduction — background, problem, questions, aim, objectives, significance, scope, novelty |
| 2 | Literature review — supply chain disruption analytics, causal discovery from observational data, graph-augmented generation, and the evaluation of generated explanations |
| **3** | **Research methodology** — dataset, derived ground truth, experimental design, framework, metrics with formulae, ethics, limitations, per-experiment flows |
| **4** | **Implementation and analysis** — architecture, phased implementation, plain-English pseudocode, prompt contract, infrastructure, provenance controls, defects found |
| **5** | **Results and discussion** — every condition and ablation in detail, statistics, faithfulness, calibration, reproducibility, confirmatory hold-out, error analysis, synthesis |
| **6** | **Conclusion** — narrative summary, contributions to knowledge, answers to the research questions, practical implications, future recommendations |

Chapters 3 to 6 follow.

---

# Chapter 3 — Research Methodology

## 3.1 Research Design Logic

### 3.1.1 Philosophical position

The study is positivist and quantitative. Causal structure is treated as a property of the operational system that can be estimated from records, and the quality of a diagnostic system is treated as something measurable against a declared reference rather than something to be judged by a reader's impression. Where a question cannot be answered quantitatively — whether the derived labels match expert judgement — the study says so and builds the instrument rather than substituting a qualitative assertion.

One consequence deserves stating early. Because the reference labels are produced by a rule rather than by human annotation, the study's own ground truth is a construct whose validity must itself be examined. The methodology therefore includes a **diagnostic for its own circularity** (§3.4.6 and §5.1.1), and Chapter 5 reports the ceiling that circularity imposes before reporting any comparison.

### 3.1.2 Why a within-subjects controlled comparison

Every condition is evaluated on the identical frozen case set. This choice is load-bearing for three reasons.

First, it permits **paired statistical testing**, which conditions on the cases where two conditions disagree and ignores the cases where both are right or both wrong. With 100 cases the paired test has materially more power than an unpaired test on the same data, and it is also the correct test: the two conditions are not independent samples, they are two measurements of the same cases.

Second, it ensures a difference between conditions **cannot be attributed to sample variation**, because there is no sampling difference to attribute it to.

Third, it allows the comparison programme to be organised as a **ladder in which each rung removes exactly one component**. EXP-05 and EXP-06, for instance, share byte-identical retrieval — the same graph, the same candidate paths in the same order, the same near-ties — so any difference between them is attributable to generative selection and to nothing else. That is an ablation, not a comparison of two systems.

### 3.1.3 Pre-registration discipline

Thresholds were frozen in `config/thresholds.yaml` on 25 September 2026, with a version number, a freeze date, and a header stating that modification after experimentation invalidates every downstream measurement and requires a new experiment identifier and disclosure in the thesis. Seventeen numbered decisions are recorded in `docs/DECISION_LOG.md`, each with the evidence that produced it.

Two commitments were recorded before any model call and are reported here because both were tested:

- **If the proposed system did not exceed the performance floor or graph traversal alone, the method would not be tuned until a favourable result appeared.** The result would be reported and analysed. This was honoured: the framework does not beat the statistical baseline on Task A, and no threshold was revisited in response.
- **Family membership for statistical correction would be fixed in code before correction was applied.** This is implemented in `src/evaluation/family.py`, where five confirmatory and seven exploratory comparisons are declared as module-level constants, so a comparison cannot be reclassified after its p-value is seen.

## 3.2 Dataset Description

### 3.2.1 Selection against criteria declared before inspection

Three candidate datasets were profiled against ten criteria declared before any was examined. Four criteria were non-negotiable: an **observed** rather than inferred symptom; hourly or finer temporal resolution; candidate causes present in the same records as the symptom; and sufficient breadth of entities and time for spatial and temporal hold-out.

| Criterion | FreshRetailNet-50K | Supplier network | LaDe last-mile |
|---|---|---|---|
| Symptom observed, not inferred | ✓ hourly stock flags | ✗ | ✗ |
| Temporal resolution | ✓ hourly | ✗ static | ✓ event-level |
| Candidate causes co-located | ✓ weather, promo, holiday | partial | ✗ |
| Entity hierarchy | ✓ city / store / product / 3 category levels | ✓ | partial |
| Breadth for hold-out | ✓ 18 cities × 90 days | ✗ | partial |
| Scale | ✓ 4,500,000 rows | ✗ 17,474 edges | ✓ 472,419 |
| Public and citable | ✓ | ✓ | ✓ |
| Multi-hop plausible | ✓ documented censoring | ✓ | ✗ |
| Class balance achievable | ✓ | unknown | ✗ |
| Licence permits research use | ✓ | ✓ | ✓ |
| **Score** | **29 / 30** | **10 / 30** | **9 / 30** |

Both rejected datasets fail on the decisive requirement. Neither records the symptom hour by hour, so in both the stockout itself would have to be *inferred* before any cause could be attributed to it — which would make the ground truth a product of two stacked inferences rather than of a measurement. The supplier-network data was nonetheless retained as a record, because it is the dataset EXP-09 would have required, and its rejection is the reason EXP-09 is out of scope (D-017).

### 3.2.2 Structure of the primary dataset

| Property | Value |
|---|---|
| Rows | 4,500,000 store–product–day records |
| Hourly observations | approximately 108,000,000 |
| Cities | 18 |
| Stores | 898 |
| Products | 865 |
| Category levels | 3 (`first_category_id`, `second_category_id`, `third_category_id`) |
| Period | 90 days, 28 March to 25 June 2024 |
| Hold-out month boundary | 27 May 2024 |

Each row carries 19 source columns, of which the following are used:

| Column | Type | Role |
|---|---|---|
| `hours_sale` | array[24] | hourly units sold — the demand signal |
| `hours_stock_status` | array[24] | hourly availability flag — **the symptom** |
| `stock_hour6_22_cnt` | int | the dataset's own out-of-stock hour count, used to validate the trading window |
| `discount` | float | price multiplier; promotion active if below 1.0 |
| `activity_flag` | int | promotional activity indicator |
| `holiday_flag` | int | public holiday indicator |
| `precpt` | float | precipitation — the weather driver |
| `avg_temperature`, `avg_humidity`, `avg_wind_level` | float | further weather context, supplied to the model as evidence |
| `store_id`, `product_id`, `city_id` | int | entity identifiers for stratification and hold-out |
| `dt` | date | date, for temporal hold-out and lag features |

### 3.2.3 Trading window, and why it had to be validated

The trading window is **hours 6 to 21 inclusive** — sixteen hours — with the slice taken as `6:23` to include hour 22 where the dataset records it. This was not assumed. It was established by computing the out-of-stock hour count from `hours_stock_status` and checking it against the dataset's own `stock_hour6_22_cnt` column on 200,000 sampled rows.

The check was necessary. An initial off-by-one in the slice boundary produced spurious mid-day restock detections, which would have inflated the `LATE_REPLENISHMENT` class with cases that were never restocked at all. Because `LATE_REPLENISHMENT` versus `REPLENISHMENT_FAILURE` is precisely the distinction the onset-hour insight is built on, an error there would have corrupted the most defensible part of the ground truth. This is recorded as a validation finding rather than buried as a bug fix.

### 3.2.4 Defining the symptom: what counts as a disruption

**44.3%** of store–product–days contain some stockout. In fresh grocery, selling out is normal operation rather than a disruption, and labelling half the dataset as broken would make every subsequent measurement meaningless.

A disruption is therefore defined relative to the series' own history:

> A store–product–day is **disruption-grade** if its out-of-stock hours exceed **both** the 90th percentile of that specific store–product series **and** an absolute floor of **3 hours**.

| Stage | Share of rows | Cases |
|---|---:|---:|
| Any stockout | 44.3% | ~1,993,500 |
| **Disruption-grade** | **7.82%** | **351,739** |

The percentile and the floor are both pre-registered. The percentile makes the definition entity-relative, so a product that routinely sells out by noon is not flagged for doing so; the floor prevents a series with an unusually clean history from having a one-hour gap promoted to a disruption.

### 3.2.5 Deriving the root cause

Six quantities are computed for every disruption case, each relative to that store–product series' own history rather than to a chain-wide average:

| Quantity | Definition | Pre-registered threshold |
|---|---|---|
| `onset` | first out-of-stock hour within the trading window | 6 = opening |
| `oos_hours` | out-of-stock hours in the window | floor 3, plus series p90 |
| `rate_z` | pre-onset selling rate, z-scored against the series' own mean | `surge_z` = **1.0** |
| `precpt_z` | precipitation, z-scored against that city's 90-day mean | `weather_z` = **1.0** |
| `oos_freq_7d` | share of the previous 7 days stocked out | `chronic_freq_7d` = **0.3**, min 3 periods |
| `prev_oos_hours`, `prev_rate_z` | previous day's stockout hours and suppressed rate | 4 hours, z ≥ 1.5, consecutive days required |
| `midday_restock` | whether stock returned during the day after an empty opening | boolean |
| `discount`, `activity_flag`, `holiday_flag` | promotional and calendar context | discount < 1.0 or flag = 1 |

The rule assigns one of six classes, or `AMBIGUOUS` where no rule fires:

| Class | Signature |
|---|---|
| `REPLENISHMENT_FAILURE` | out of stock at opening, never restocked — no trading preceded it, so demand cannot be the cause |
| `LATE_REPLENISHMENT` | out of stock at opening, restocked mid-day |
| `CHRONIC_UNDERSTOCK` | recurs on more than 30% of the preceding 7 days, without a rate surge |
| `DEMAND_SURGE_WEATHER` | early depletion with `rate_z` > 1 and `precpt_z` > 1 |
| `DEMAND_SURGE_PROMO` | early depletion with `rate_z` > 1 and a promotion or holiday active |
| `DEMAND_SURGE_UNEXPLAINED` | early depletion with `rate_z` > 1 and no identified driver |
| `AMBIGUOUS` | no rule fires — retained as the abstention test set |

**A validation finding that changed the rule.** The original design had a single supply-side class. Inspection showed that **35.29%** of stores that open without stock are restocked during the day, which is a structurally different failure — a scheduling problem rather than a carrier problem, with a different owner and a different remedy. The class was split in two. This is reported as a correction rather than presented as the original design.

### 3.2.6 Measured class distribution over the full corpus

| Class | Count | Share |
|---|---:|---:|
| `REPLENISHMENT_FAILURE` | 82,683 | 23.51% |
| `CHRONIC_UNDERSTOCK` | 71,308 | 20.27% |
| `DEMAND_SURGE_PROMO` | 69,613 | 19.79% |
| `DEMAND_SURGE_UNEXPLAINED` | 46,324 | 13.17% |
| `AMBIGUOUS` *(abstention set)* | 41,400 | 11.77% |
| `DEMAND_SURGE_WEATHER` | 23,183 | 6.59% |
| `LATE_REPLENISHMENT` | 17,228 | 4.90% |
| **Attributable total** | **310,339** | 88.23% |

**Majority-class floor over the full corpus: 26.64%** (`REPLENISHMENT_FAILURE`).

The threshold configuration producing this distribution was chosen by sensitivity analysis over **12 candidate configurations**, against four criteria declared *before* the analysis was run:

| Criterion | Requirement | Satisfied |
|---|---|---|
| C1 | `AMBIGUOUS` share between 10% and 25% | 11.77% ✓ |
| C2 | no attributable class below 5% | min 4.90% — marginal, accepted |
| C3 | majority-class floor below 60% | 26.64% ✓ |
| C4 | threshold must have a conventional statistical interpretation | `surge_z` = 1.0 = one standard deviation ✓ |

Eight of twelve configurations satisfied the quantitative criteria. `surge_z = 1.0` was preferred because one standard deviation above an entity's own mean is the conventional operationalisation of "unusual" and requires no post-hoc justification; `chronic_freq_7d = 0.3` was selected on the declared tie-break, yielding the lowest ambiguity among passing configurations while retaining 41,400 cases for abstention evaluation.

### 3.2.7 Chain depth: evidence that the problem is genuinely multi-hop

Gold chains are assigned by a declared template per class. Depth measured across all 310,339 attributable cases (hops counted as edges, not nodes):

| Hops | Cases | Share | Band |
|---:|---:|---:|---|
| 1 | 71,308 | 22.98% | shallow |
| 2 | 88,608 | 28.55% | shallow |
| 3 | 46,324 | 14.93% | medium |
| 4 | 92,796 | 29.90% | deep |
| 6 | 11,303 | 3.64% | deep |

| Band | Cases | Share |
|---|---:|---:|
| ≤ 2 hops | 159,916 | 51.53% |
| 3 hops | 46,324 | 14.93% |
| ≥ 4 hops | 104,099 | **33.54%** |

Mean depth 2.66, maximum 6. One third of all attributable cases require four or more hops, which is the quantitative justification for treating this as a multi-hop problem rather than a classification problem with extra steps.

The six-hop band is the **censored-demand feedback loop**:

```
PrecipitationAnomaly
  → DemandRateSurge          (customers buy more than usual)
    → EarlyDepletion         (the shelf empties before closing)
      → ExtendedStockout     (a long gap with nothing on the shelf)
        → CensoredDemand     (recorded sales look low — nobody could buy)
          → UnderstatedForecast  (tomorrow's order is sized from that figure)
            → ReplenishmentFailure / OpenStockout  (the store opens empty again)
```

Confirmed in **11,303 cases** spanning 9,176 store–product series, 875 stores and all 18 cities, averaging 15.29 hours without stock. The loop is genuinely circular — the stockout hides the demand that would have prevented the next stockout — and it is the single most interesting structure in the data, which is why 20 cases of it are deliberately over-sampled into the evaluation set.

### 3.2.8 The frozen evaluation set

200 cases, stratified by class **and by chain depth** so that Task B is viable, sampled with seed 42, and frozen.

| Stratum | n | Gold hops | Task |
|---|---:|---:|---|
| `CHRONIC_UNDERSTOCK` | 25 | 1 | A |
| `REPLENISHMENT_FAILURE` | 25 | 2 | A |
| `LATE_REPLENISHMENT` | 25 | 2 | A |
| `DEMAND_SURGE_UNEXPLAINED` | 35 | 3 | A + B |
| `DEMAND_SURGE_WEATHER` | 35 | 4 | A + B |
| `DEMAND_SURGE_PROMO` | 35 | 4 | A + B |
| `FEEDBACK_LOOP` | 20 | 6 | A + B |

The 20 feedback-loop cases resolve under the labelling rule to `REPLENISHMENT_FAILURE` (18) and `LATE_REPLENISHMENT` (2), because the loop terminates in an empty opening. The resulting label distribution over all 200 cases is therefore:

| Class | All 200 | Development (1–100) | Confirmatory (101–200) |
|---|---:|---:|---:|
| `REPLENISHMENT_FAILURE` | 43 | 20 | 23 |
| `DEMAND_SURGE_UNEXPLAINED` | 35 | 18 | 17 |
| `DEMAND_SURGE_PROMO` | 35 | 15 | 20 |
| `DEMAND_SURGE_WEATHER` | 35 | 22 | 13 |
| `LATE_REPLENISHMENT` | 27 | 13 | 14 |
| `CHRONIC_UNDERSTOCK` | 25 | 12 | 13 |
| **Task B cases (≥ 3 hops)** | **125** | **64** | **61** |
| **From the hold-out month** | **40** | 17 | 23 |

**Manifest and integrity.** The set is recorded in `data/processed/gold_200_manifest.json` with SHA-256 prefix **`bfeb38a57954b3db`** and nine automated checks, all passing: total exactly 200; `case_id` unique; strata exact; hold-out ≥ 40; no `AMBIGUOUS` case; all disruption-grade; Task B ≥ 100; no null arrays; feedback hops exactly 6. An automated test (`tests/test_gold_set.py`) fails if the file changes, and every run asserts `assert_gold_unchanged` before scoring, so every condition in this thesis was scored against the same cases.

**Statistical power, declared in advance.** At 200 cases the minimum detectable effect is *d* ≈ 0.28 for Task A at 80% power, and *d* ≈ 0.36 for Task B. A 2,000-case silver expansion was specified (`silver_test`, which would reduce this to *d* ≈ 0.09) and left disabled, because at three seeds per condition it would have consumed roughly thirty times the available token allowance. This is a declared limitation, not an oversight, and it is the reason minimum detectable effects are reported beside every null result.

### 3.2.9 A limitation intrinsic to this design, stated before any result

Labels are a deterministic function of six measured quantities. **Any method fitted on those same quantities is therefore measuring its ability to recover the rule, not its ability to reason about causation.**

This is not a peripheral caveat; it conditions every Task A result in Chapter 5, and it was anticipated in writing before the proposed framework was built. The methodology responds in three ways rather than noting the problem and proceeding: the graph's node activation uses quantiles **learned from a training corpus** rather than the rule's thresholds (§3.4.3), so the framework cannot recover the rule arithmetically; a diagnostic condition establishes the tautology ceiling explicitly (§3.4.6); and a human annotation instrument is built to test the labels against independent judgement (§3.6.1).

## 3.3 End-to-End Experimental Design

### 3.3.1 Design type

Within-subjects controlled comparison with ablation. Seven conditions and five ablations, each evaluated on the identical 100-case development set, with the proposed framework and its nearest competitor additionally evaluated on the reserved 100-case confirmatory set.

### 3.3.2 The seven conditions and what each isolates

| ID | Graph | LLM | Configuration | Isolates |
|---|:---:|:---:|---|---|
| EXP-00 | — | — | majority class of the retrieval pool | the performance floor |
| EXP-01 | — | ✓ | raw record only, no retrieval, no examples | what a language model achieves unaided |
| EXP-02 | — | ✓ | sentence-embedding retrieval, top 5 labelled neighbours | whether similarity suffices where structure is claimed necessary |
| EXP-03 | ✓ | — | conditional lift over the rule's feature family, **learned** quantile bins | the value of generative reasoning over statistical association |
| EXP-04 | ✓ | — | the same estimator at **the rule's own thresholds** | **diagnostic:** the tautology ceiling of a derived-label benchmark |
| EXP-05 | ✓ | — | backward beam search, path chosen by maximum accumulated weight | what the graph contributes without generative selection |
| **EXP-06** | ✓ | ✓ | **the proposed framework** | the system under test |

Each rung differs from its neighbour by one component. EXP-00 → EXP-01 adds a language model. EXP-01 → EXP-02 adds retrieval. EXP-05 → EXP-06 adds generative selection over **byte-identical** retrieval. EXP-03 → EXP-04 changes only the bin boundaries, which is what makes the second a diagnostic rather than a competitor.

### 3.3.3 The five ablations

| ID | Change from EXP-06 | Question |
|---|---|---|
| ABL-01 | `max_hops = 1` | is multi-hop search necessary at all? |
| ABL-02 | `max_hops = 2` | at what depth does performance saturate? |
| ABL-03 | `max_hops = 3` | " |
| ABL-06 | all edge weights set to 1.0 | does statistical estimation of weights contribute? |
| ABL-07 | abstention disabled | what does the ability to decline cost? |

Three further ablations are implemented and unrun: ABL-04 (no temporal filter), ABL-05 (no ontological filter), and ABL-08 (larger model, `openai/gpt-oss-120b`, same family and prompt so the comparison isolates capability).

### 3.3.4 Two evaluation tasks, reported separately

**Task A — root-cause localisation.** All evaluated cases (100 development, 100 confirmatory). Gold floor 21.50% on the evaluation set; 26.64% on the natural corpus.

**Task B — chain reconstruction.** Restricted to cases whose gold chain has **three or more hops**: 64 of the first hundred, 61 of the second. Gold floor 28.00%; 46.28% on the natural corpus.

The two are never combined into a single headline figure. Reporting one number across both would overstate multi-hop performance, because the shallow cases are solvable without constructing a chain at all — a two-node prediction scores well on direction and badly on nothing.

### 3.3.5 Development and confirmatory halves

| Half | Cases | Used for |
|---|---|---|
| Development | annotation order 1–100 | every tuning decision, every prompt revision, every threshold fallback |
| **Confirmatory** | annotation order 101–200 | **opened once**, with every parameter frozen |

Nothing but the majority-class baseline touched the confirmatory half before the final run. Where the two halves disagree, **the confirmatory figure stands and the development claim is withdrawn**, which is what happens to the Task A comparison against similarity retrieval in §5.13.

### 3.3.6 Replication and the noise floor

Generative conditions are run at three seeds (42, 43, 44). Deterministic conditions consume no model and are run once; when compared against a seeded condition, the single deterministic run is reused against each seed.

Because the provider is non-deterministic even at `temperature: 0.0`, the three seeds establish a measured noise floor of approximately **4 pp**, and no single-seed difference below it is claimed anywhere in Chapter 5.

### 3.3.7 Leakage discipline

Recorded as decision D-005 and enforced by assertion. **No baseline may default to the full input**, because a baseline with access to data the framework does not have is not a baseline.

| Setting | Baselines fitted on | Graph fitted on |
|---|---|---|
| Main evaluation | all cases except the 200 evaluation cases | all cases except the 200 evaluation cases |
| Temporal hold-out | days 1–60 only | days 1–60 only |
| Spatial hold-out | each entity's own history only | cities 1–12 only |

`require_fit_mask: true` means a run that omits the mask fails rather than silently training on evaluation data. The EXP-02 retrieval pool is built by explicitly excluding every evaluation case — 310,339 attributable cases reduced to 310,139, then proportionally sampled to 20,001 — and the exclusion is asserted at build time.

A leak of exactly this kind was found and fixed during implementation: `NodeActivator().fit()` was running on the full pool *before* the hold-out mask was applied, so activation boundaries for the transfer conditions were learned partly from held-out data. The fix moves the mask ahead of the fit (§4.8).

## 3.4 Methodological Framework

Six stages. Stages 1 to 3 build the benchmark; stages 4 and 5 build and query the causal structure; stage 6 is the only stage in which a language model participates.

### 3.4.1 Stage 1 — Symptom identification

Hourly availability flags are scanned per store–product–day. Out-of-stock hours within the trading window are counted and compared against the series' own 90th percentile and the 3-hour floor. Surviving cases are retained with their onset hour, duration, and mid-day restock flag.

*Input:* 4,500,000 rows. *Output:* 351,739 disruption cases. *No model, no graph.*

### 3.4.2 Stage 2 — Feature derivation and labelling

The six attribution quantities are computed, each entity-relative. The deterministic rule assigns a class; a declared template assigns the gold chain for that class.

*Output:* 310,339 attributable cases with labels and chains, 41,400 ambiguous.

### 3.4.3 Stage 3 — Graph estimation corpus and node activation

A corpus of **40,000 cases** is assembled: **20,000 disruption cases and 20,000 ordinary days**, with every evaluation case excluded.

The inclusion of ordinary days is a deliberate design decision rather than a convenience. Estimating conditional lift on disruption cases alone would **select on the dependent variable**: every case in the corpus would already have failed, so the probability of the terminal state would be 1 and every lift into it would collapse to unity. The control cases restore the denominator.

Node activation boundaries are then learned from this corpus as quantiles — never from the labelling rule's thresholds. The learned cuts are:

| Node quantity | Learned cut |
|---|---:|
| `rate_ratio` | 1.5765 |
| `precpt` | 5.6053 |
| `oos_freq_7d` | 0.5714 |
| `oos_hours` | 9.0 |
| `prev_oos` | 2.0 |
| `onset_early` | 11.0 |
| `extended` | 3.0 |

Comparison with §3.2.5 shows these are **not** the rule's thresholds — `oos_freq_7d` activates at 0.5714 against the rule's 0.3, and `precpt` at an absolute 5.6053 against the rule's z-scored 1.0. This is the anti-circularity mechanism: the framework cannot recover the labelling rule by arithmetic because it is not given the rule's boundaries.

### 3.4.4 Stage 4 — Causal graph construction under three filters

**Filter 1 — Temporal precedence.** Only ontology-declared directions are admitted, and a cause must precede its effect. Free to apply, and it removes the majority of spurious candidates.

**Filter 2 — Ontological whitelist.** The declared ontology in `config/ontology.yaml` is published and auditable. An edge type absent from `allowed_edges` **cannot exist in the graph**, regardless of how strong its association is. Four edges are additionally declared **forbidden** explicitly rather than merely omitted, so that their absence is a claim rather than an oversight:

| Forbidden edge | Why |
|---|---|
| `ExtendedStockout → PrecipitationAnomaly` | a stockout cannot cause rain |
| `ExtendedStockout → PromoEvent` | a stockout cannot cause a promotion |
| `EarlyDepletion → DemandRateSurge` | reverses the causal direction |
| `OpenStockout → ReplenishmentFailure` | reverses the causal direction |

The ontology declares **12 node types** in four layers:

| Layer | Node types |
|---|---|
| context | `PrecipitationAnomaly`, `PromoEvent`, `HolidayEvent` |
| state | `ChronicUnderstock`, `UnderstatedForecast` |
| event | `DemandRateSurge`, `EarlyDepletion`, `ExtendedStockout`, `CensoredDemand`, `ReplenishmentFailure`, `LateReplenishment`, `OpenStockout` |
| entity | `Store`, `Product`, `City`, `CategoryL1–L3` *(identifiers, not causal nodes)* |

Eight node types are declared **valid chain terminals** (`root_candidates`): the three context nodes, `ChronicUnderstock`, `ReplenishmentFailure`, `LateReplenishment`, `UnderstatedForecast`, and `DemandRateSurge`.

The inclusion of `DemandRateSurge` as a root in its own right is a correction recorded in the decision log. When no upstream driver is identified — no rainfall anomaly, no promotion, no holiday — the surge itself is the furthest back the evidence reaches, which is precisely what `DEMAND_SURGE_UNEXPLAINED` denotes. Omitting it left every such case with no valid terminal and therefore no retrievable path at all.

**Filter 3 — Statistical association.** For each surviving candidate, conditional lift is estimated on the 40,000-case corpus, tested with a Fisher exact test, and corrected across all candidates with Benjamini–Hochberg at α = 0.05 with minimum support 30. Confidence intervals are Katz log-ratio intervals.

The resulting graph — **13 edges over 12 node types** — is reproduced in full, because it is the object the entire retrieval stage operates over:

| Edge | From → To | Lift | 95% CI | p (adj.) | Support | Lag |
|---|---|---:|---|---:|---:|---:|
| `e_000` | `PrecipitationAnomaly → DemandRateSurge` | 1.119 | [1.082, 1.158] | 5.9e-15 | 2,686 / 8,000 | 0 |
| `e_001` | `PromoEvent → DemandRateSurge` | 1.153 | [1.126, 1.180] | 3.1e-102 | 7,378 / 21,336 | 0 |
| `e_002` | `HolidayEvent → DemandRateSurge` | 1.363 | [1.330, 1.397] | 4.3e-282 | 6,009 / 14,696 | 0 |
| `e_003` | `DemandRateSurge → EarlyDepletion` | **2.275** | [2.228, 2.324] | < 1e-300 | 7,471 / 12,000 | 0 |
| `e_004` | `DemandRateSurge → ExtendedStockout` | 1.380 | [1.368, 1.392] | < 1e-300 | 11,047 / 12,000 | 0 |
| `e_005` | `EarlyDepletion → ExtendedStockout` | 1.495 | [1.485, 1.506] | < 1e-300 | 10,915 / 10,945 | 0 |
| `e_006` | `ExtendedStockout → CensoredDemand` | 1.499 | [1.462, 1.538] | < 1e-300 | 8,653 / 26,678 | 0 |
| `e_007` | `CensoredDemand → UnderstatedForecast` | 1.000 | [1.000, 1.000] | — | 0 / 8,653 | **1** |
| `e_008` | `UnderstatedForecast → ReplenishmentFailure` | **5.449** | [5.304, 5.599] | < 1e-300 | 4,662 / 5,875 | 0 |
| `e_009` | `ReplenishmentFailure → OpenStockout` | **5.450** | [5.339, 5.564] | < 1e-300 | 5,825 / 5,825 | 0 |
| `e_010` | `LateReplenishment → OpenStockout` | **5.450** | [5.339, 5.564] | < 1e-300 | 1,514 / 1,514 | 0 |
| `e_011` | `OpenStockout → ExtendedStockout` | 1.463 | [1.451, 1.474] | < 1e-300 | 7,159 / 7,339 | 0 |
| `e_012` | `ChronicUnderstock → ExtendedStockout` | 1.194 | [1.180, 1.207] | 2.7e-277 | 9,091 / 11,421 | 0 |

Two features of this table are reported rather than smoothed over.

First, **`e_007` is structural, not estimated.** It spans a one-day lag and therefore cannot be estimated within a case; it is retained at neutral weight 1.0 with provenance recorded as `structural: lagged, not estimable within-case`. Discarding it would have severed the feedback loop, which is the deepest and most interesting structure in the data; silently assigning it an estimated weight would have been a fabrication. The honest option is to keep it, mark it, and declare the marking.

Second, **`e_004` (`DemandRateSurge → ExtendedStockout`) was added during construction**, recorded as decision D-014. Requiring `EarlyDepletion` as the sole route left **32.5%** of surge-driven stockouts in the corpus with no path to the terminal — a surge can empty a shelf at any hour, not only early. The addition was verified on the corpus, not on the evaluation set. It is also the edge that the counterfactual necessity analysis independently rediscovers in §5.11.2, since it is the alternative route that makes every `EarlyDepletion` step *rerouted* rather than *critical*.

### 3.4.5 Stage 5 — Retrieval

Backward beam search from the symptom (`ExtendedStockout`) towards any declared root candidate.

| Parameter | Value | Reason |
|---|---|---|
| `max_hops` | 5 | gold chains reach 6 nodes = 5 edges |
| `beam_width` | 20 | retains near-ties for the model to discriminate |
| `min_edge_weight` | 0.1 | admits the structural edge at 1.0 and excludes nothing estimated |
| `max_incoming_per_node` | **50** | fan-out cap, D-011 |
| cycle guard | on | the ontology contains a deliberate feedback loop |

Only nodes whose learned activation condition is satisfied by *this* case's evidence are traversable, so retrieval is case-conditional rather than a static enumeration of graph paths.

**Gate 2 — a retrieval check performed before any prompt was written.** Recall at 10 was measured on the evaluation set with a declared stopping rule: continue above 0.80, widen and retry between 0.50 and 0.80, and **stop and rebuild the graph below 0.50**. The gate initially read **0.730**, which triggered the D-014 investigation; after the missing edge was added it read **0.910 (PASS)**, and EXP-05 was re-run so that EXP-05 and EXP-06 share identical retrieval.

Recall is reported **both with and without the fan-out cap**, as pre-registered. The two figures are identical, which establishes that the remaining 9% ceiling belongs to the ontology rather than to the engineering — a distinction that matters because the two have different remedies.

### 3.4.6 Stage 6 — Generative selection, explanation and abstention

The model receives four blocks: the case's raw evidence; the conditions active in this case; the candidate paths ranked by accumulated weight, each with its edge identifiers and weights; and the edge table it may cite from. It also receives the permitted node vocabulary.

Two principles are stated explicitly in the system prompt, because both were anticipated failure modes:

> **1. Edge weights are population averages, not case evidence.** A lift of 1.15 means that cause raises the odds of the effect by 15% across thousands of cases. It says nothing about how strongly the condition holds here. A promotion of 5% off and rainfall at three times its threshold may carry similar edge weights while being very different evidence in this case. Prefer the path whose conditions are most strongly supported by THIS record, and say so when you override the higher-scoring path.
>
> **2. Timing still reveals cause.** A store already empty when it opens did not sell out, because no trading had happened. A store that had stock at opening and emptied during the day was consumed by demand.

The output contract is a fixed JSON schema:

| Field | Purpose |
|---|---|
| `verdict` | `diagnosis` or `insufficient_evidence` |
| `chosen_path` | the index of the selected candidate, or null |
| `root_cause` | one label from the declared list |
| `ranked_causes` | top three, enabling acc@3 |
| `chain` | the ordered node sequence, which must match the selected path |
| `evidence_refs` | edge identifiers, which must appear in the supplied table |
| `overrode_top_path` | true if the model did not select path [1] |
| `narrative` | two or three sentences a store manager would understand |
| `confidence` | a number between 0 and 1 |

The instruction that the model should *say so when it overrides the higher-scoring path* makes the override auditable, and the resulting flag is what allows §5.11 to distinguish generative discrimination from weight-following.

**The diagnostic condition.** EXP-04 is constructed at this stage by refitting the statistical estimator at the labelling rule's own thresholds rather than the learned quantiles. It is the only condition in the study permitted to see the rule's boundaries, and it exists solely to establish what a perfect rule-recoverer scores. It is registered as a diagnostic and never reported as a baseline.

## 3.5 Metrics with Formulae

Let *C* be the evaluated cases, *ŷ* the predicted label, *y* the derived label, *P* the predicted chain and *G* the gold chain (as ordered node sequences, compared as sets where set operations appear).

### 3.5.1 Task A — root-cause localisation

**Accuracy at rank k.** The headline is acc@1; acc@3 is reported because `ranked_causes` makes it available and because it separates "wrong" from "nearly right".

$$\text{acc@}k = \frac{1}{|C|}\sum_{c \in C} \mathbb{1}\left[y_c \in \text{top-}k(\hat{y}_c)\right]$$

**Macro F1.** The unweighted mean of per-class F1, so a class with twelve cases counts as much as one with forty-three. This is reported alongside accuracy throughout, because accuracy alone conceals exactly the failure mode that matters — a condition can score well while a minority class collapses entirely.

$$\text{macro-F1} = \frac{1}{|L|}\sum_{l \in L} \frac{2 P_l R_l}{P_l + R_l}, \qquad P_l = \frac{TP_l}{TP_l + FP_l}, \quad R_l = \frac{TP_l}{TP_l + FN_l}$$

**Depth-stratified accuracy.** Every metric is additionally reported over three pre-registered depth bands — 1–2, 3, and 4–6 hops — because a condition that performs well only on shallow cases is not solving the multi-hop problem.

### 3.5.2 Task B — chain reconstruction

**Path precision, recall, F1 and F2.**

$$P = \frac{|P \cap G|}{|P|}, \qquad R = \frac{|P \cap G|}{|G|}, \qquad F_1 = \frac{2PR}{P+R}$$

$$F_\beta = \frac{(1+\beta^2)PR}{\beta^2 P + R}, \qquad F_2 = \frac{5PR}{4P + R}$$

F2 weights recall twice as heavily as precision, which is the right asymmetry for this task: **omitting a causal step is worse than including a redundant one**, because the omitted step may be the actionable one.

**Exact match.** The proportion of cases where the predicted chain equals the gold chain exactly, as an ordered sequence.

$$\text{exact} = \frac{1}{|C_B|}\sum_{c \in C_B} \mathbb{1}\left[P_c = G_c\right]$$

**Directional accuracy.** Of the adjacent pairs in the predicted chain whose two nodes both appear in the gold chain, the proportion appearing in the correct relative order. Let *A* be that set of adjacent pairs:

$$\text{dir} = \frac{1}{|A|}\sum_{(a,b) \in A} \mathbb{1}\left[\text{pos}_G(a) < \text{pos}_G(b)\right]$$

This cannot be satisfied by naming the right nodes in the wrong sequence, which a set-overlap metric cannot detect. It is, however, **gameable by predicting short chains** — a two-node chain contains exactly one ordered pair, so direction is nearly free — which is why the next metric is mandatory beside it.

**Hop completeness.** The proportion of gold *intermediate* nodes recovered, excluding the root and the terminal:

$$\text{hop} = \frac{1}{|C_B|}\sum_{c \in C_B} \frac{\left|P_c \cap \text{interior}(G_c)\right|}{\left|\text{interior}(G_c)\right|}$$

This exposes a two-node stub that scores 0.875 on direction while recovering 5% of the actual chain, which is precisely the EXP-03 result in §5.6.

**Chain quality conditional on the label.** Because four distinct gold chains cover all Task B cases, the chain is largely determined by the label. The dependence is measured explicitly rather than assumed negligible:

$$\text{exact} \mid \text{correct label}, \qquad \text{exact} \mid \text{wrong label}, \qquad n_{\text{distinct gold chains}}$$

### 3.5.3 Faithfulness

**Grounding rate.** The proportion of cited edge identifiers that exist in the graph:

$$\text{grounding} = \frac{\left|\{r \in R : r \in E\}\right|}{|R|}$$

where *R* is the multiset of citations across all cases and *E* the graph's edge identifiers.

**Invented nodes.** The count of assertions naming a node type outside the declared twelve-type vocabulary. A violation of either kind is recorded as a prediction error, never as an exception, so fabrication remains measurable.

**Counterfactual necessity.** For each non-terminal node *v* of a produced chain, suppress *v* from the activated set and re-run retrieval:

| Classification | Condition |
|---|---|
| CRITICAL | no path survives, or the recovered root changes |
| REROUTED | a different path reaches the same root |
| INERT | the same path and the same root are recovered |

Reported as the share of each outcome, and stratified by node type and by position in the chain. The test calls **no language model**, which isolates the graph's contribution and leaves the model's selection fixed; running it through the model would confound the two.

### 3.5.4 Self-assessment

**Expected calibration error**, over bins *B*:

$$\text{ECE} = \sum_{b \in B} \frac{|b|}{n}\left|\text{acc}(b) - \overline{\text{conf}}(b)\right|$$

Reported in **two forms simultaneously**, with 10 bins each:

- **equal-width**, the conventional estimator; and
- **equal-mass** (adaptive), which places an equal number of cases in each bin.

Both are necessary here because the model emits only **seven to eleven distinct confidence values** per run, leaving three or four of ten equal-width bins populated. The two estimators can then disagree materially, and quoting only the favourable one would be a selection the study's own discipline forbids. Each report also carries `n_distinct_confidence`, `n_populated_bins`, and an automatic `granularity_warning` when the estimate should be read as indicative.

**Abstention precision and recall**, reported with denominators exposed:

$$\text{abst-}P = \frac{\left|\text{abstained} \cap \text{should abstain}\right|}{\left|\text{abstained}\right|}, \qquad \text{abst-}R = \frac{\left|\text{abstained} \cap \text{should abstain}\right|}{\left|\text{should abstain}\right|}$$

The evaluation set contains no `AMBIGUOUS` cases by construction, so `should abstain` is empty: **precision is 0 whenever the system abstains at all, and recall is undefined.** The metric is reported with that note attached rather than omitted, because omitting it would hide that the abstention evaluation is incomplete.

**Selective prediction.** The confidence threshold *τ* is swept, and at each point:

$$\text{coverage}(\tau) = \frac{\left|\{c : \text{conf}_c \geq \tau\}\right|}{|C|}, \qquad \text{risk}(\tau) = 1 - \text{acc}\left(\{c : \text{conf}_c \geq \tau\}\right)$$

**Area under the risk–coverage curve (AURC)** summarises the trade-off; **coverage at a target accuracy** gives the operating point; and the **Spearman correlation between threshold and accuracy** diagnoses whether the curve is informative at all — a flat or negative correlation means the condition cannot be operated selectively, regardless of its overall accuracy.

The covered subset is chosen **by the framework** at each threshold and every baseline is re-scored on that same subset, so the comparison remains paired throughout.

### 3.5.5 Retrieval and efficiency

**Recall at k**, reported with and without the fan-out cap:

$$\text{recall@}k = \frac{1}{|C|}\sum_{c \in C} \mathbb{1}\left[\text{root}(G_c) \in \text{top-}k\left(\text{retrieved}(c)\right)\right]$$

**Near-tie accuracy.** Accuracy restricted to cases where the top two candidate paths differ in accumulated weight by less than `near_tie_gap = 0.10` (D-006). This isolates the subset on which weight-following cannot decide and generative discrimination must.

**Efficiency.** Mean latency per case, total tokens, error count, and cost at the provider's published rate.

### 3.5.6 Statistical procedure

Paired throughout, because all conditions are measured on the same cases.

**McNemar exact test.** A two-sided binomial test on the discordant pairs under H₀: *p* = 0.5. The *exact* form is used rather than the chi-square approximation because with 100 cases the discordant count is often small and several comparisons have a zero cell, where the approximation is unreliable:

$$p = 2 \min\left(\Pr[X \leq f], \Pr[X \geq f]\right), \qquad X \sim \text{Binomial}(f + b,\ 0.5)$$

where *f* is the count of cases the second condition fixes and *b* the count it breaks.

**Bootstrap confidence interval.** 10,000 resamples over cases, paired, with a fixed seed so the interval is reproducible; percentile method at 2.5% and 97.5%.

**Cochran's Q** for an omnibus test of *k* conditions on binary per-case correctness, with *R_i* the number of conditions correct on case *i*, *C_j* the number of cases correct for condition *j*, and *T* = Σ *C_j*:

$$Q = \frac{(k-1)\left(k \sum_j C_j^2 - T^2\right)}{k T - \sum_i R_i^2}, \qquad Q \sim \chi^2_{k-1}$$

Verified during implementation to reduce **exactly** to McNemar at *k* = 2 (Q = 12.800 by both routes), which is the correct sanity check for this statistic.

**Friedman test** for an omnibus test on a continuous per-case measure (path F1), with *R_j* the mean rank of condition *j* over *n* cases:

$$\chi^2_F = \frac{12n}{k(k+1)}\left[\sum_j R_j^2 - \frac{k(k+1)^2}{4}\right], \qquad \chi^2_F \sim \chi^2_{k-1}$$

**Nemenyi post-hoc.** Two conditions differ if their mean ranks differ by more than the critical difference, where *q_α* is the studentised range statistic at *α* divided by √2:

$$\text{CD} = q_\alpha \sqrt{\frac{k(k+1)}{6n}}$$

This controls error across all *k*(*k*−1)/2 = 15 pairs simultaneously, which is the appropriate correction when a ranking over all conditions is reported.

**Wilcoxon signed-rank test** for paired continuous comparison of two conditions where the differences are not assumed normal.

**Multiplicity correction at two levels.**

- **Within a comparison:** Holm–Bonferroni across the three seeds, adjusted *p* for the *i*-th smallest of *k* raw values being min(1, (*k* − *i* + 1)·*p*₍ᵢ₎), enforced monotone non-decreasing.
- **Across comparisons:** Holm–Bonferroni across the family of **five pre-registered confirmatory comparisons**. The **seven exploratory comparisons** — those arising from the results rather than the design — are reported uncorrected and labelled as hypothesis-generating. Family membership is fixed as a module-level constant in `src/evaluation/family.py` so it cannot be decided after seeing a p-value.

Three seeds are reduced to one p-value under **three schemes reported together**, because the choice is not neutral and selecting one after seeing the results is exactly the freedom this procedure exists to remove:

| Scheme | Definition | Property |
|---|---|---|
| worst | max over seeds | conservative, and the right default since seeds share cases and are **not** independent |
| median | the middle seed | the central estimate |
| Fisher | χ² = −2 Σ ln *p*ᵢ on 2*k* df | standard for **independent** p-values, hence anti-conservative here |

A comparison significant under all three is reported as **significant**; under none as **not significant**; under some but not all as **DISPUTED**, with an explicit note that it must not be reported as a clean null.

**Minimum detectable effect.** Reported beside every null result. A null means one of two very different things — the effect is absent, or the study could not have seen it — and reporting "not significant" without this number invites the reader to assume the first. Since McNemar is a binomial test on the discordant pairs, what limits detection is how often the conditions disagree, not the sample size. For *b* discordant pairs, the smallest split reaching significance is found and the implied gap reported:

$$\text{MDE} = \frac{100(2k^* - b)}{b}, \qquad k^* = \min\left\{k : \Pr\left[\text{Binomial}(b, 0.5) \text{ two-sided} \geq k\right] < \alpha\right\}$$

**Benjamini–Hochberg FDR** at α = 0.05 is used for graph edge selection (a different question from condition comparison, where family-wise control is appropriate).

## 3.6 Ethical Considerations

### 3.6.1 Human participants

The annotation study uses the candidate and the project supervisor as annotators. Research personnel assessing their own research materials are not human subjects, which is expected to place the exercise outside the scope of human-subjects review. **Written confirmation from the institution's ethics office is a registered prerequisite (Gate 0)** and is outstanding; the annotation study will not be run before it is obtained.

The instrument itself is built and is designed so that its outcome cannot be steered: 50 cases stratified by class, a 10-case pilot for protocol refinement, **the labelling rule's input quantities withheld from the annotator with the withholding enforced by an assertion in `src/annotation/build_annotation_set.py`**, and both possible outcomes pre-committed in `docs/ANNOTATION_PROTOCOL.md` before any annotation. Agreement is reported as Cohen's κ, and a ranking re-score is computed so that a near-miss is distinguishable from a disagreement.

### 3.6.2 Data

FreshRetailNet-50K is a public research dataset containing no personal data. Records describe store–product–day aggregates — units sold, availability, weather, promotional flags — and no individual customer or employee is identifiable, directly or by combination of fields. No attempt at re-identification is made and none is possible from the fields used.

### 3.6.3 Automation, employment and the human in the loop

The framework is explicitly **diagnostic and non-agentic**. It produces an explanation for a human to act on and takes no action in any external system. This is a design position with an ethical motivation: the realistic deployment is triage, in which the system answers the cases it is confident about and routes the rest to a planner, and the abstention mechanism exists precisely so that low-evidence cases reach a person rather than receiving a confident guess.

The selective-prediction analysis in §5.11.4 is the quantitative form of this commitment: it reports what fraction of cases the system should be permitted to answer, rather than assuming it should answer all of them.

### 3.6.4 Honest reporting

Two pre-commitments bear on research integrity and were both tested.

The first is the no-tuning commitment of §3.1.3. The framework does not beat the statistical baseline on Task A; the deficit is reported in §5.9 as **disputed** rather than being resolved by selecting the seed-combination scheme that makes it disappear. Of the three schemes, median and Fisher make the deficit significant and worst-seed does not; an earlier version of the analysis reported only the single scheme that favoured the framework, and that was corrected to report all three with an explicit DISPUTED flag.

The second is the reserved confirmatory half. It was opened once, with every parameter frozen, and the result — the Task A advantage over similarity retrieval disappearing entirely — is reported as the headline rather than the development figure.

### 3.6.5 Environmental and resource cost

All generative work across the entire study consumed **6,874,707 tokens** over 26 runs and 2,600 model-scored cases (3,526,730 prompt + 3,347,977 completion), at an estimated **\$1.27** at the provider's published rate. Deterministic conditions consume no tokens. The figure is reported because a study advocating generative methods in an operational setting should state what they cost.

## 3.7 Limitations

Grouped by what they threaten.

### Threats to the validity of the ground truth

- **Derived labels are not yet validated against human judgement.** The instrument is built; the study is not run. Until it is, Task A measures recovery of the labelling rule rather than causal reasoning. **This is the study's largest outstanding threat to validity** and is stated as such rather than deferred to future work.
- **Gold chains are templates.** Four distinct chains cover all 64 development Task B cases, so naming the label supplies the chain by lookup. §5.1.2 quantifies the dependence; the claim is narrowed to *"given that it identified the cause, did it also lay out the canonical route"*.
- **The residual class is defined negatively.** `DEMAND_SURGE_UNEXPLAINED` means no driver was identified, which makes it both the hardest class to predict and the one most sensitive to the thresholds of the other rules.

### Threats to the precision of the comparisons

- **Sample size.** 100 development and 100 confirmatory cases; Task B rests on 64 and 61. The 2,000-case silver expansion was specified and left disabled for token-budget reasons. Minimum detectable effects are reported beside every null.
- **One seed on the confirmatory half.** The hold-out comparison is a single run, so its direction and magnitude are clear but its precision is not.
- **Provider non-determinism.** 62–83% three-seed unanimity establishes a ~4 pp noise floor, which is wide relative to several of the differences of interest.

### Threats to generality

- **Single model and single provider.** All generative results use `openai/gpt-oss-20b` through one API. The capability ablation is implemented and unrun, so no claim of model-independence is made.
- **One dataset, one country, one retail format, 90 days.** No claim is made about other formats, other geographies, or seasonal coverage beyond the observed quarter.
- **A 13-edge graph.** Both null results — edge weighting and depth beyond three hops — are specific to a graph this sparse and may not hold for a richer ontology.
- **RQ4 partially answered.** Spatial and temporal hold-out are implemented; the structurally different network is out of scope (D-017).

### Threats to interpretation

- **Confidence is self-reported.** It is a number the model emits, not a learned estimator, and it takes only 7–11 distinct values per run.
- **Abstention is evaluated against a set with nothing to abstain on.** Precision is 0 by construction and recall undefined until the 41,400-case ambiguous set is run.
- **Causal claims are associational.** Temporal precedence and ontological constraint reduce spurious structure; they do not identify causal effects, and no interventional claim is made anywhere in this thesis.

## 3.8 Experiment Flows in Detail

Each condition is described by what it receives, what is deliberately withheld, what it isolates, and how its result should be read.

### EXP-00 — Majority-class baseline

*Receives:* nothing but the class distribution of the retrieval pool.
*Predicts:* the most frequent class for every case.
*Isolates:* the performance floor.
*Reading:* **20.00%** on the evaluation set. This is not a trivial number — a single class covers a fifth of the cases — and every subsequent figure must be read against 20%, not against zero. Chain metrics are also non-zero (path F1 0.321), because the majority class's template chain overlaps the gold chains of other classes.
*Cost:* no model, no tokens.

### EXP-01 — Unstructured language model

*Receives:* the raw hourly record, the store's own typical figures, weather and promotional flags, and the permitted label vocabulary.
*Withheld:* the graph, retrieval, worked examples, and — critically — **all six derived attribution quantities**. Their absence is enforced by a unit test, because a leak here would make the condition a rule-recoverer rather than a baseline.
*Isolates:* what a language model achieves on this task unaided.
*Reading:* the value of structure is measured against this, and the class-level decomposition is where the interest lies rather than in the headline.

### EXP-02 — Similarity retrieval (vector RAG)

*Receives:* everything EXP-01 receives, plus the **five most similar cases** from a 20,001-case pool, each with its recorded label and gold chain, retrieved by cosine similarity over `all-MiniLM-L6-v2` sentence embeddings (384 dimensions). The pool excludes every evaluation case, asserted at build time.
*Withheld:* the causal graph and path retrieval.
*Isolates:* whether similarity suffices where causal structure is claimed necessary.
*Reading:* this is a **serious competitor, not a strawman** — it is cheap, requires no ontology, and reaches three-quarters accuracy with perfect grounding and good calibration. Any claim for the proposed framework must be justified against this, not against EXP-01.

### EXP-03 — Statistical association

*Receives:* conditional lift over the labelling rule's feature family, binned at quantiles **learned from the training pool**.
*Withheld:* the language model entirely; the rule's own thresholds.
*Isolates:* the value of generative reasoning over statistical association.
*Reading:* a legitimate baseline, but one fitted on the rule's quantities. Its high Task A accuracy should be read as *a rule-recovery model recovering the rule*, and its chain metrics read beside it: §5.6 shows it produces two-node stubs.
*Cost:* no model, no tokens.

### EXP-04 — Rule recovery (diagnostic, not a baseline)

*Receives:* the same estimator as EXP-03, at **the labelling rule's own thresholds**.
*Isolates:* the tautology ceiling of a derived-label benchmark.
*Reading:* **100.00% by construction.** This is arithmetic, not a finding. It is registered in the experimental design as a diagnostic and is never reported as a competitor; its only function is to establish where the ceiling is, so that EXP-03's 91% can be located on the same continuum rather than mistaken for a different kind of result.

### EXP-05 — Graph traversal without generative reasoning

*Receives:* the full causal graph and case-conditional backward beam search.
*Path chosen by:* maximum accumulated edge weight — argmax, no model.
*Isolates:* what the graph contributes without generative selection.
*Reading:* this condition has the **best causal ordering in the study** and poor attribution accuracy, which is the mirror image of EXP-03. Following maximum weight produces consistently ordered chains; what it cannot do is discriminate among competing routes, because edge weights are population averages that say nothing about this case.
*Cost:* no model, no tokens; latency effectively zero.

### EXP-06 — The proposed framework

*Receives:* EXP-05's retrieval — **byte-identical**, same graph, same candidate paths, same order, same near-ties — plus the case's evidence, the active conditions, the ranked candidate paths with edge identifiers and weights, and the citable edge table.
*Permitted to:* select a path, explain it citing edge identifiers, flag an override of the top-ranked path, state a confidence, or return `insufficient_evidence`.
*Isolates:* generative selection, and nothing else, relative to EXP-05.
*Reading:* because retrieval is identical, the EXP-05 → EXP-06 difference is attributable to selection alone. This is the study's central positive claim and the cleanest ablation in it.

### The ablations

| ID | Mechanism | What a null would mean |
|---|---|---|
| ABL-01 | `max_hops = 1` | multi-hop search is unnecessary |
| ABL-02 | `max_hops = 2` | two hops suffice |
| ABL-03 | `max_hops = 3` | three hops suffice |
| ABL-06 | all weights set to 1.0 | conditional lift, Fisher tests and BH correction contribute nothing to ranking |
| ABL-07 | abstention disabled; **flat-LLM fallback on no-path cases** | the ability to decline is free |

The ABL-07 mechanism deserves a note. An earlier implementation disabled abstention by rewriting the *model's* chosen verdict, which reached no case that mattered: every abstention in the framework was **structural** — retrieval found no path, so the model was never consulted. The flag was genuinely read, so the configuration guard passed it, and the ablation reported the unablated condition. The corrected mechanism falls back to unstructured reasoning on no-path cases, which is the honest counterfactual. The flawed run is archived as `abl_07_seed42_flag_ineffective` rather than deleted.

### Out of scope, recorded

| ID | Status |
|---|---|
| ABL-04 (no temporal filter), ABL-05 (no ontology filter) | implemented, unrun |
| ABL-08 (larger model, `gpt-oss-120b`) | implemented, unrun — would test model dependence |
| EXP-07 (spatial hold-out), EXP-08 (temporal hold-out) | implemented; registered as **underpowered for significance, descriptive only** |
| EXP-09 (multi-tier supplier propagation) | **out of scope, D-017** — requires a rejected dataset plus its own labelling, ontology and graph |

---

# Chapter 4 — Implementation and Analysis

## 4.1 Architecture

### 4.1.1 Module structure

The system is 47 Python modules across ten packages, 8,524 lines including tests, with a six-file test suite. File counts below include each package's `__init__.py`.

| Package | Files | Responsibility |
|---|---:|---|
| `src/core/` | 5 | data contracts, configuration loading, provenance hashing, runtime assertions |
| `src/labeling/` | 3 | symptom identification, the attribution rule, feedback-loop detection |
| `src/annotation/` | 4 | the human annotation instrument and its scoring |
| `src/graph/` | 5 | estimation corpus, node activation, conditional lift, graph assembly |
| `src/retrieval/` | 2 | backward beam search and recall measurement |
| `src/reasoning/` | 5 | provider client, prompt construction, response rendering, grounding verification |
| `src/baselines/` | 2 | entity-relative deviation helpers *(orphaned — see below)* |
| `src/evaluation/` | 7 | metrics, aggregation, paired comparison, omnibus, family correction, selective prediction |
| `src/runner/` | 6 | **all seven conditions**, sharded execution, resume, scoring |
| `src/reporting/` | 7 | tables, figures, error analysis, explainability, staleness detection |

| Test file | Guards |
|---|---|
| `test_gold_set.py` | the frozen evaluation set's hash and its nine manifest checks |
| `test_assertions.py` | leakage guards, config-consumption guard, gold-unchanged assertion |
| `test_grounding.py` | citation verification and the invented-node detector |
| `test_retrieval.py` | beam search, cycle guard, fan-out cap, path construction |
| `test_pipelines.py` | each condition's input assembly, including the EXP-01 withholding test |
| `test_dossier.py` | evidence rendering and prompt assembly |

47 tests pass. Two were found stale during the study and repaired: a stub model client whose signature predated the addition of per-call seeds, and a retrieval test passing tuples where the path type was expected.

### 4.1.2 Design rules the implementation enforces

Four rules are enforced mechanically rather than by convention, because each guards against a failure that produces a *plausible but wrong* result rather than a crash.

**A single data-contract boundary was specified, and only partly adopted.** `src/core/schema.py` declares frozen dataclasses — `Event`, `CausalEdge`, `Chain` — intended as the contract every downstream module would consume, so that a change to a source column name would break at one boundary rather than silently altering a derived quantity. In the delivered system **these dataclasses are not imported anywhere**: feature derivation was implemented directly on the pandas frame inside `src/labeling/build_gold_200.py`, and the causal graph is read and written as JSON rather than as `CausalEdge` objects. `src/baselines/deviation.py`, which held the entity-relative z-scoring helpers, is orphaned for the same reason — the z-scoring was reimplemented inline. The intended discipline is therefore stated here as a design rule that the implementation did not keep, rather than as one it enforced. The guard that does exist and does work is the pre-registered column validation at ingest (§3.2.3), which caught an off-by-one in the trading window.

**A configuration may not declare behaviour that nothing reads.** `assert_config_consumed(exp_id, cfg)` refuses any experiment configuration containing a flag no code consumes. This exists because four such flags were found: running those ablations would have completed successfully and reported the *unablated* condition as the ablation result.

**Provenance is scoped to output-affecting settings only.** `science_config_hash()` normalises the configuration, drops infrastructure keys (`rate_limits`, `retry`, `pricing_per_1m_tokens`), and hashes the remainder. The earlier implementation hashed raw file text, so editing a comment changed the stamp and four distinct stamps existed across runs that were scientifically identical.

**Fabrication is recorded, never raised.** A citation that does not resolve or a node outside the vocabulary is written to the result row as a prediction error. If it raised an exception the run would fail and the fabrication would never appear in a metric.

## 4.2 Implementation Phases

### Phase 1 — Corpus preparation

Raw records are ingested and normalised; disruptions identified against the series-relative threshold; the six attribution quantities derived; labels and gold chains assigned; the feedback loop detected; and the 200-case evaluation set sampled, stratified, frozen and hash-locked with its manifest.

*Gate:* the nine manifest checks must all pass, and the hash must match on every subsequent run.

### Phase 2 — Graph construction

The 40,000-case estimation corpus is assembled with every evaluation case excluded and a manifest written. Node activation boundaries are fitted **on the masked corpus only**. Candidate edges pass the temporal, ontological and statistical filters in that order, and the resulting graph is written with per-edge effect size, interval, adjusted p-value, support and provenance.

*Gate:* the ontology's forbidden edges must be absent from the output, and the activation cuts must differ from the labelling rule's thresholds.

### Phase 3 — Retrieval validation

Recall at *k* is measured on the evaluation set **before any prompt is written**, with and without the fan-out cap. This ordering is deliberate: if the correct root is not retrievable, no amount of prompt engineering recovers it, and discovering that after writing prompts wastes the effort and risks tuning the prompt to compensate for a broken graph.

*Gate 2:* continue above 0.80; widen and retry between 0.50 and 0.80; stop and rebuild below 0.50. First reading **0.730** → triggered the D-014 investigation → second reading **0.910 PASS**.

### Phase 4 — Experimental execution

Deterministic conditions run locally in seconds. Generative conditions run across a pool of provider keys, sharded, with each shard checkpointing independently so a failure loses one shard rather than a run.

### Phase 5 — Analysis

Per-seed scoring; cross-seed aggregation with means, standard deviations and ranges; paired comparison with bootstrap intervals and minimum detectable effects; omnibus testing; family-wise correction; ablation analysis; selective prediction; error taxonomy; counterfactual path ablation; then tables and figures generated directly from the stored metrics with a staleness detector that flags any figure older than the metrics it draws from.

## 4.3 Pseudocode in Plain English

Twelve steps, each with what it consumes and what it produces.

**Step 1 — Find the failures.**
Read the hourly availability flags for each store–product–day. Count the hours the product was unavailable during trading hours. Keep the day as a disruption only if that count exceeds **both** the ninetieth percentile for that particular store and product **and** a floor of three hours. Doing it relative to the series' own history matters: nearly half of all days contain some stockout, and in fresh grocery selling out is normal business, not a disruption.
*In:* 4.5 million rows. *Out:* 351,739 disruption cases.

**Step 2 — Describe each failure in its own terms.**
For every disruption, compute six quantities, each measured against that store and product's own history rather than a chain-wide average: the hour it first went out of stock; how long it stayed out; how fast it was selling compared with its normal rate; how unusual the rainfall was for that city; how often it ran out in the preceding week; and how long it was out the previous day. Also record whether stock came back during the day.
*In:* 351,739 cases. *Out:* the same cases with six derived quantities each.

**Step 3 — Assign a cause and a chain.**
Apply the declared rule. If it was already out of stock when the store opened and stock never returned, the delivery failed. If it was out at opening but stock returned mid-day, the delivery was late. If it runs out repeatedly week after week without selling unusually fast, the stock level is chronically too low. If it sold unusually fast and the rainfall was unusual, weather drove the demand; if a promotion or holiday was running, that did; if neither, the surge is real but unexplained. If no rule fires, mark it ambiguous and keep it — those cases become the test of whether the system can say "I don't know." Attach the declared chain for whichever cause was assigned.
*Out:* 310,339 attributable cases with labels and chains, 41,400 ambiguous.

**Step 4 — Build the evaluation set and lock it.**
Sample 200 cases stratified by cause **and** by chain depth, so that enough cases have three or more hops for chain reconstruction to be measurable. Ensure at least forty come from a month held out of everything else. Compute a hash of the resulting file and store it with a manifest of checks. Make an automated test fail if the file ever changes, and have every experiment assert the hash before it scores anything.
*Out:* 200 cases, hash `bfeb38a57954b3db`, split into a development half and a confirmatory half that nothing will touch until the end.

**Step 5 — Assemble a corpus the graph can be estimated from.**
Draw twenty thousand disruption cases and twenty thousand ordinary days, excluding every evaluation case. Include the ordinary days deliberately: if the corpus contained only failures then every case in it has already failed, the probability of failure is one, and every measured relationship into failure collapses to meaning nothing.
*Out:* a 40,000-case corpus with a manifest recording the exclusion.

**Step 6 — Learn when each node type counts as active.**
For each node type in the ontology, learn from the corpus the boundary above which the underlying quantity counts as active — as a quantile of the corpus, never as the labelling rule's threshold. If the rule's own numbers were used here the system could reconstruct the answer by arithmetic, and the whole evaluation would be circular.
*Out:* seven learned activation cuts, verifiably different from the rule's thresholds.

**Step 7 — Build the causal graph.**
Take every relationship the published ontology permits. Discard any that runs backwards in time or that the ontology forbids. For each survivor, measure how much more often the effect occurs when the cause is present than when it is not, test whether that difference could have arisen by chance, and correct for the fact that many relationships are being tested at once. Keep what survives, recording for each edge its strength, its confidence interval, its corrected p-value and how many cases support it. Keep the one relationship that spans two days at neutral strength and mark it as structural rather than measured, because it cannot be estimated inside a single case — and say so, rather than inventing a number for it.
*Out:* 13 edges over 12 node types, each fully attributed.

**Step 8 — Check the answer is reachable before asking for it.**
For each evaluation case, search the graph backwards from the symptom and list the candidate root causes it reaches. Measure how often the correct one appears in the top ten. Measure it twice, once with the fan-out limit and once without, so that a ceiling imposed by the search can be told apart from a ceiling imposed by the ontology. If the correct root rarely appears, stop and fix the graph — no prompt can recover an answer that was never retrieved.
*Out:* recall at ten of 0.910, identical with and without the cap. (The first reading was 0.730, which is what led to finding a missing edge.)

**Step 9 — Retrieve candidate chains for one case.**
Work out which node types this case's evidence actually supports, using the learned boundaries. Search backwards from the symptom towards any declared root cause, following only edges whose source node is active in this case and whose strength clears the minimum. Never revisit a node already on the path, because the ontology deliberately contains a loop. Never expand more than fifty incoming edges from any one node. Keep the best twenty partial paths at each step. Return the surviving complete paths ordered by accumulated strength.
*Out:* a ranked list of candidate chains, each with its edge identifiers, for this one case.

**Step 10 — Ask the model to choose and explain.**
Present four things: the case's raw evidence, which conditions are active in it, the candidate chains with their edge identifiers and strengths, and the table of edges it is allowed to cite. Tell it two things explicitly — that the strengths are population averages and say nothing about how strongly a condition holds in *this* case, so it should prefer the chain this record supports most strongly and say so if it overrides the top-ranked one; and that timing still reveals cause, because a store already empty at opening cannot have sold out. Require a single JSON object: the chosen path, the root cause, the top three causes ranked, the chain, the edge identifiers it relied on, whether it overrode the top path, a two-or-three sentence explanation a store manager would understand, and a confidence between zero and one. Permit it to answer `insufficient_evidence` instead.
*Out:* one structured response per case.

**Step 11 — Verify every claim.**
Check that each cited edge identifier exists in the graph. Check that every node named appears in the declared twelve-type vocabulary. Check that the returned chain matches the path the model said it selected. Record the grounding rate and any invented node. Treat a violation as a wrong prediction, not as a crash — if it crashed the run, the fabrication would never reach a metric and the faithfulness result would be vacuous.
*Out:* per-case verification flags alongside the prediction.

**Step 12 — Score, replicate, test and confirm.**
Compute root-cause metrics on all cases and chain metrics on the cases with three or more hops, plus faithfulness, calibration under two binning schemes, abstention with its denominators exposed, latency and tokens. Repeat the whole run at three seeds and report the mean with its spread, because the provider is not deterministic even at temperature zero. Compare conditions in pairs on the same cases, correct across the three seeds and then across the pre-declared family of confirmatory comparisons, and report the minimum detectable effect beside every null. Run an omnibus test across all conditions before claiming any individual pair. Finally, re-run the headline comparison on the hundred cases reserved at the start, change nothing, and report those figures as the confirmatory result — and where they disagree with the development figures, withdraw the development claim.
*Out:* every number in Chapter 5.

## 4.4 Component Pseudocode

Three components warrant their own expansion, because each contains a decision that affects the results.

### 4.4.1 Backward beam search

```
Given:  a case, the graph, the learned activation cuts
Return: candidate chains, ranked

 1. Determine the active node set: for each node type, check whether this
    case's corresponding quantity clears the learned cut.
 2. Begin with a single partial path containing only the symptom node.
 3. Repeat up to max_hops times:
 4.     For each partial path, take its earliest node.
 5.         List the incoming edges to that node, capped at 50.
 6.         Discard any edge whose source is not active in this case.
 7.         Discard any edge whose weight is below the minimum.
 8.         Discard any edge whose source already lies on this path.
 9.         Extend the path by each surviving edge.
10.     Keep the best 20 partial paths by accumulated weight.
11.     Set aside any path whose earliest node is a declared root candidate.
12. Return the set-aside complete paths, ordered by accumulated weight.
```

Step 8 is the cycle guard and is not optional: the ontology contains `CensoredDemand → UnderstatedForecast → ReplenishmentFailure → OpenStockout → ExtendedStockout → CensoredDemand`, a deliberate loop, and without the guard the search would not terminate. Step 5's cap is the pre-registered fan-out limit, and because recall is reported with and without it, the cap can be shown not to be the binding constraint.

### 4.4.2 Grounding verification

```
Given:  a model response, the graph, the declared vocabulary
Return: verification flags

1. For each identifier in evidence_refs, check it appears in the graph's
   edge table. Count resolutions and failures.
2. For each node named in the returned chain, check it appears in the
   twelve declared node types. Count any that does not.
3. Check the returned chain matches the candidate path the model said it
   chose.
4. Write grounding_rate, n_invalid_refs and n_invented_nodes to the result
   row. If any is non-zero, mark the case as a prediction error and keep
   going.
```

### 4.4.3 Counterfactual path ablation

```
Given:  the correctly answered cases and their produced chains
Return: a necessity classification per step

1. For each correctly answered case:
2.     For each non-terminal node on its produced chain:
3.         Remove that node from the case's active set.
4.         Re-run retrieval with everything else unchanged.
5.         If no path survives, or the recovered root differs:  CRITICAL
6.         Else if the recovered path differs:                  REROUTED
7.         Else:                                                INERT
8. Report the shares, and stratify by node type and by chain position.
```

No model is called at any point. That is deliberate: it isolates what the graph contributes and leaves the model's selection fixed, whereas routing the counterfactual through the model would confound retrieval necessity with model behaviour.

## 4.5 The Prompt Contract

Three prompt variants exist, one per generative condition, sharing a common vocabulary block so the label space is identical across conditions.

| Condition | System prompt | User prompt contents |
|---|---|---|
| EXP-01 | `SYSTEM` | evidence only |
| EXP-02 | `SYSTEM` | evidence + five labelled neighbours |
| EXP-06 | `SYSTEM_GRAPH` | evidence + active conditions + ranked candidate paths + citable edge table |

Keeping the system prompt for EXP-01 and EXP-02 identical is what makes their difference attributable to retrieval; `SYSTEM_GRAPH` differs because the task differs — the model is instructed that its job is **to choose among the candidates, not to invent one**.

Structured output is requested in JSON mode. A per-call fallback exists: if the provider rejects the request with `json_validate_failed`, the response-format constraint is dropped **for that call only** and the response parsed leniently, so one malformed structured-output attempt does not discard a case. `max_tokens` is set to 3,000, because the model emits reasoning tokens before its answer — approximately 1,150 observed on a simple case — and 1,500 risks truncating the JSON mid-object, which would present as a parse failure rather than as the truncation it is.

## 4.6 Infrastructure Engineering

The infrastructure is reported because two of the study's defects originated there, and because the rate-limit regime materially shaped what was feasible.

### 4.6.1 The rate-limit regime, measured rather than assumed

The configuration initially recorded the provider's published developer-plan figures. Those were wrong for the tier actually used. The real ceilings were read off the bodies of HTTP 429 responses during the seed-44 runs:

| Limit | Published assumption | **Measured** |
|---|---|---|
| Tokens per minute | 250,000 | **8,000** |
| Tokens per day | — | **200,000** |

Both are enforced **per organisation, not per key**, which is the fact that determined the whole execution strategy. At roughly 3,000 tokens per call, 8,000 TPM is under three calls per minute per organisation. Runs are therefore sharded across many keys resolving to different accounts rather than parallelised on one, and a 100-case run at three seeds is a matter of hours rather than minutes.

### 4.6.2 Honouring the provider's stated wait

A per-minute throttle is not an error, and treating it as one was the study's most costly infrastructure defect. The original retry used exponential backoff from a 2-second base over four attempts — 2, 4, 8, 16 seconds — against a 20-second rate window. Every attempt retried before the window reopened, all four were consumed, and recoverable cases were recorded as permanent failures.

The 429 body states the exact wait (`"try again in 20.115s"`). That figure is now parsed and honoured verbatim, with its **own retry budget** separate from the error budget:

| Budget | Attempts | For |
|---|---|---|
| `attempts` | 4 | genuine errors (500, 502, 503, 529) |
| `rate_limit_retries` | 8 | throttles, waiting the stated duration up to 90 s |

This is recorded as decision D-016.

### 4.6.3 Key pool, sharding and resume

| Mechanism | Behaviour |
|---|---|
| Shared key pool | all keys available to all shards; a shard falls through to the next key on quota exhaustion or key rejection |
| `KeyInvalid` vs `QuotaExhausted` | a 401 or expired key never recovers and is dropped; an exhausted quota is retried later. Conflating the two caused twelve dead keys to be counted as live |
| Resume | `completed(exp, seed)` unions **all** shard files, so the work can be re-sharded differently without re-running completed cases |
| Wait condition | triggered by **measured no-progress**, not by an empty key list |
| Embedding pre-warm | the sentence-embedding index is built once before sharding, not per shard |

A defect in the first version assigned `keys[i]` to shard *i*, which meant only the first *N* keys were ever tried and the rest of the capacity was stranded. The shared pool replaced it.

### 4.6.4 What was deliberately removed

Two utilities for probing remaining quota were written and then deleted, because probing **charges the allowance it claims to measure**: a probe requesting `max_tokens = 60000` across twelve keys reserves 720,000 tokens against a 200,000-per-day ceiling. Quota probing was removed from run planning entirely, and capacity is now inferred from observed progress.

## 4.7 Reproducibility and Provenance Controls

| Control | Mechanism |
|---|---|
| Frozen thresholds | `config/thresholds.yaml` v1.0, frozen 25 Sept 2026, with a header stating that modification requires a new experiment ID and disclosure |
| Frozen evaluation set | SHA-256 prefix `bfeb38a57954b3db`, nine manifest checks, asserted before every scoring run |
| Decision record | `docs/DECISION_LOG.md`, D-001 to D-017, each with its evidence |
| Pinned model | provider, model identifier, temperature, `max_tokens`, JSON mode and seed recorded in every result row |
| Scoped provenance hash | `science_config_hash()` over output-affecting configuration only |
| Re-stamping ledger | `results/provenance_restamps.jsonl` records every re-stamp rather than overwriting silently |
| Mixed-stamp refusal | the scoring stage refuses to merge rows carrying different configuration stamps |
| Minimum-usable-cases refusal | the scoring stage refuses to score fewer than 100 usable cases |
| Three-seed replication | 42, 43, 44 for every generative condition |
| Reserved confirmatory half | opened once, with every parameter frozen |
| Figure staleness detector | `src/reporting/stale_figures.py` flags any figure older than the metrics it draws from |
| Archived flawed runs | kept with descriptive suffixes rather than deleted |

The archived runs are worth naming, because keeping them is part of the provenance claim rather than housekeeping:

| Archive | Why it was superseded |
|---|---|
| `exp_06_seed42_unseeded` | its `run_started` timestamp precedes the fix that threaded the seed through to the provider, so it was genuinely unseeded. Re-running moved the headline from 85.00% to **79.00%** |
| `abl_07_seed42_flag_ineffective` | the abstention flag reached no case that mattered (§3.8) |
| `exp_05_seed42_pre_d014` | predates the added `DemandRateSurge → ExtendedStockout` edge |
| `causal_graph_no_ontology`, `causal_graph_no_temporal` | the ABL-04 and ABL-05 graphs, built and retained though those ablations are unrun |

## 4.8 Defects Found During Execution

Six defects are reported in full. Each would have produced a **plausible but wrong** result rather than an obvious failure, which is precisely the class of problem a reader of results cannot detect and an author is therefore obliged to disclose.

### 4.8.1 An ablation that did not fire

Disabling abstention rewrote the verdict the *model* chose. Every abstention in the framework was structural — retrieval found no path, so the model was never consulted — so the flag reached none of the seven affected cases. The flag was genuinely read, so the configuration-consumption guard passed it; only inspecting the affected rows revealed the problem. **Had this gone unnoticed, the thesis would have reported "abstention costs nothing" on the basis of a run in which abstention was never disabled.** Fixed by falling back to unstructured reasoning on no-path cases.

### 4.8.2 Configuration flags that nothing read

Four flags appeared in experiment configurations with no consumer anywhere in the codebase. Running those ablations would have completed successfully and reported the unablated condition as the ablation result. `assert_config_consumed()` now refuses any configuration declaring behaviour no code implements, with an explicit `out_of_scope` escape for conditions deliberately not run.

### 4.8.3 A provenance stamp that was meaningless

The `config_hash` recorded on every result row was computed from raw configuration file text, so editing a comment changed it; four distinct stamps existed across runs that were scientifically identical, and the mixed-stamp refusal in the scoring stage would therefore have blocked legitimate merges while permitting illegitimate ones. Replaced with `science_config_hash()` over normalised, output-affecting configuration only (D-015).

### 4.8.4 A leak in the hold-out fit

`NodeActivator().fit(pool)` ran on the full pool **before** the hold-out mask was applied, so activation boundaries for the spatial and temporal transfer conditions were learned partly from held-out data. The transfer results would have been optimistic by an unknown margin. Fixed by moving `fit_mask()` ahead of the fit.

### 4.8.5 An unseeded run reported as seeded

EXP-06 seed 42 was executed before the fix that threaded the per-call seed through to the provider; its `run_started` timestamp (05:42:23) precedes that fix (~06:25). It was detected by timestamp comparison rather than by any difference in output, since an unseeded run looks exactly like a seeded one. Archived and re-run. **The headline fell from 85.00% to 79.00%** — a 6 pp overstatement that would otherwise have stood as the thesis's central result.

### 4.8.6 A run that could stop short silently

After quota probing was removed (§4.6.4), the resume loop's wait condition became unreachable, so runs raced through their attempt budget without ever pausing for the rate window to reopen and terminated with incomplete shards. What made this visible was the scoring stage's refusal to score fewer than 100 usable cases — a guard written for a different reason. Fixed by triggering the wait on measured no-progress.

### 4.8.7 Two analysis errors in my own working

Both are reported because they bear on the honesty of the statistics rather than on the code.

The first: an early version of the family-wise correction reported a single seed-combination scheme, and that scheme was the only one of three under which the EXP-06 versus EXP-03 deficit became non-significant (worst-seed *p* = 0.0618, against median 0.0338 and Fisher 0.00086). Choosing it was exactly the freedom family correction exists to remove. The module now reports all three and flags the comparison **DISPUTED**.

The second: an independently computed directional accuracy of 0.803 disagreed with the registered metric's 1.000. The discrepancy was in the definition, not the data — the registered metric counts only **adjacent** predicted pairs whose nodes both appear in the gold chain, whereas the ad-hoc computation counted all pairs. The registered definition is the one reported, and it is stated explicitly in §3.5.2 so a reader can reproduce it.

## 4.9 Cost, Throughput and Efficiency

| Measure | Value |
|---|---|
| Generative runs | 26 |
| Model-scored cases | 2,600 |
| Prompt tokens | 3,526,730 |
| Completion tokens | 3,347,977 |
| Total tokens | 6,874,707 |
| **Total cost** | **\$1.27** |
| Tokens per 100-case run | ~270,000 |
| Errors across all runs | 0 |

| Condition | Mean latency per case | Tokens per run |
|---|---:|---:|
| EXP-06 proposed | 21.47 s | 270,139 |
| EXP-01 flat LLM | 19.78 s | 256,611 |
| EXP-02 vector RAG | 17.34 s | 288,531 |
| EXP-03 / EXP-04 / EXP-05 | < 0.001 s | 0 |

Two observations follow. The deterministic conditions are effectively free and instantaneous, which is a genuine argument in their favour that the accuracy table does not express. And the proposed framework's latency is dominated by the model call rather than by retrieval: graph traversal contributes under a millisecond, so the 21.5 s is provider latency under a heavily throttled free tier and is not a property of the method.

---

# Chapter 5 — Results and Discussion

## 5.1 How These Results Must Be Read

**Figure F1** (`results/figures/F1_task_a_vs_task_b`) plots every condition's Task A accuracy against its Task B chain quality and is the single most important figure in this chapter: the two measures are close to orthogonal, and **no condition in the study leads on both**. Read it before the tables.

Three structural properties of the benchmark condition every figure that follows, and all three are stated before any number is reported.

### 5.1.1 Task A rewards rule recovery

Labels are produced by a deterministic rule over six measured quantities (§3.2.5). Task A therefore measures reconstruction of that rule, and this is not neutral between conditions:

| Condition | Fitted on | Task A acc@1 |
|---|---|---:|
| **EXP-04** *(diagnostic)* | the rule's quantities at **the rule's own thresholds** | **100.00%** |
| **EXP-03** | the rule's quantities at **learned quantiles** | **91.00%** |
| EXP-06 | causal graph and generative selection, learned activation cuts | 79.00% |
| EXP-02 | sentence-embedding similarity to labelled neighbours | 75.67% |

EXP-04's 100% is arithmetic, not a finding — which is exactly why it is registered as a diagnostic and never as a baseline. EXP-03 is the same estimator with boundaries learned rather than copied: a legitimate baseline, but located on the same continuum rather than in a different category. Its 91% should be read as *a rule-recovery model recovering the rule*.

This was predicted in writing before the proposed framework was built: *"Graph nodes carry derived quantities → Task A becomes tautological; only Task B and faithfulness carry meaning."* The prediction was correct, and §5.1.1 is the reason Chapter 6 answers RQ2 with a split verdict rather than a single yes or no.

### 5.1.2 Task B chains are label-determined templates

The 64 development Task B cases carry only **four distinct gold chains** between them. Naming the label therefore supplies the chain by lookup, and the data confirm the dependence directly:

| Condition | n label correct | P(exact chain \| **correct** label) | P(exact chain \| **wrong** label) |
|---|---:|---:|---:|
| EXP-01 | 31 / 64 | 12.9% | **0.0%** |
| EXP-02 | 43 / 64 | **76.7%** | **0.0%** |
| EXP-05 | 37 / 64 | 29.7% | **0.0%** |
| EXP-06 | 53 / 64 | 49.1% | 9.1% |

A condition essentially cannot produce the right chain without the right label. Task B is therefore **not an independent test of causal reasoning**, and the honest description of what it measures is *"given that it identified the cause, did it also lay out the canonical route."*

The residual is nonetheless real signal. Conditional on a correct label, exact-match rates differ from 12.9% to 76.7% — a spread of more than fivefold that label accuracy cannot explain — and path F1 given a correct label ranges 0.729 to 0.885. That residual is what `chain_given_label` in `src/evaluation/metrics.py` isolates, and it is what the chain metrics in this chapter should be understood to measure.

### 5.1.3 Depth stratification changes the ranking

Every condition's accuracy is reported over three pre-registered depth bands, and the bands disagree with the headline so sharply that reporting only the aggregate would misdescribe the result. Three-seed means where applicable:

| Condition | 1–2 hops (n=36) | 3 hops (n=18) | 4–6 hops (n=46) | Headline |
|---|---:|---:|---:|---:|
| EXP-00 | 36.11% | 0.00% | 15.22% | 20.00% |
| EXP-01 | 77.78% | 55.56% | 42.75% | 57.67% |
| EXP-02 | **91.67%** | 48.15% | 73.91% | 75.67% |
| EXP-03 | **91.67%** | **88.89%** | 91.30% | 91.00% |
| EXP-05 | 77.78% | 50.00% | 60.87% | 65.00% |
| **EXP-06** | 77.78% | 61.11% | **86.96%** | 79.00% |

Two readings follow, and both matter.

**The unstructured model degrades monotonically with depth** — 77.78% to 42.75% — which is precisely the gap a causal graph is meant to close.

**EXP-06 and EXP-02 have opposite profiles.** Similarity retrieval is strongest on shallow cases (91.67%) and weaker on deep ones (73.91%); the proposed framework is the reverse (77.78% shallow, 86.96% deep). Their near-identical headlines therefore conceal two systems that succeed on different cases. This is confirmed on the untouched half in §5.13, where the same crossover appears more sharply still, and it is the single most useful practical finding in the chapter.

## 5.2 Master Results Table

All conditions on the development half. Generative conditions are three-seed means with standard deviations; deterministic conditions are single runs. **Table T1.**

| Condition | acc@1 | sd | acc@3 | macro F1 | path F1 | exact | dir | hop | ECE | invented |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EXP-00 majority | 20.00 | — | 47.00 | 0.056 | 0.321 | 0.00 | 0.000 | 0.056 | 0.066 | — |
| EXP-01 flat LLM | 57.67 | 2.08 | 88.67 | 0.556 | 0.632 | 7.29 | 0.708 | 0.574 | 0.269 | 0 |
| EXP-02 vector RAG | 75.67 | 0.58 | 97.33 | 0.754 | 0.770 | **52.08** | 0.698 | 0.727 | 0.116 | 0 |
| EXP-03 statistical | **91.00** | — | **100.00** | **0.906** | 0.640 | 0.00 | 0.875 | 0.050 | 0.094 | — |
| *EXP-04 diagnostic* | *100.00* | — | *100.00* | *1.000* | *0.673* | *0.00* | *0.969* | *0.050* | *0.001* | — |
| EXP-05 traversal | 65.00 | — | 91.00 | 0.662 | 0.748 | 17.19 | **0.953** | 0.744 | 0.170 | — |
| **EXP-06 proposed** | **79.00** | 2.00 | 93.00 | 0.793 | **0.819** | 40.10 | 0.901 | 0.726 | **0.028** | **0** |

Read across the row for EXP-03 and then across the row for EXP-06. EXP-03 leads Task A by 12 points and produces hop completeness of **0.050** against EXP-06's **0.726** — a fourteen-fold difference. That contrast is the chapter's central finding and the reason the two tasks are never merged.

## 5.3 EXP-00 — Establishing the Floor

Predicting the most frequent class in the retrieval pool for every case.

| Metric | Value |
|---|---:|
| acc@1 | **20.00%** |
| acc@3 | 47.00% |
| macro F1 | 0.056 |
| path F1 | 0.321 |
| exact match | 0.00% |
| directional accuracy | 0.000 |
| hop completeness | 0.056 |
| ECE | 0.066 |

**Technical insight.** The floor is not trivial and must be reported, not assumed. A single class covers a fifth of the evaluation set and 26.64% of the natural corpus, so every accuracy figure in this chapter is to be read against 20%, never against zero. Three further observations are worth recording. Path F1 is **0.321 despite zero exact matches**, because the majority class's template chain shares nodes with the gold chains of other classes — which establishes that a non-trivial path F1 can be achieved with no reasoning whatsoever. Directional accuracy is **0.000**, so unlike path F1 it cannot be obtained by accident. And accuracy is non-monotone in depth (36.11% / 0.00% / 15.22%), reflecting nothing but the depth composition of the majority class.

**Business insight.** A monitoring system that always attributes the most common cause is right one time in five and supplies no chain at all. That is the status quo this work is measured against, and the 20% is the number a practitioner should hold in mind when a vendor quotes an accuracy figure without a floor.

## 5.4 EXP-01 — What a Language Model Achieves Unaided

Three seeds, raw record only, no retrieval, no examples, derived quantities withheld and the withholding unit-tested.

| Metric | Mean | sd |
|---|---:|---:|
| acc@1 | **57.67%** | 2.08 |
| acc@3 | 88.67% | 2.52 |
| macro F1 | 0.556 | 0.014 |
| path F1 | 0.632 | 0.013 |
| exact match | 7.29% | 1.80 |
| directional accuracy | 0.708 | 0.063 |
| hop completeness | 0.574 | 0.043 |
| ECE | 0.269 | 0.037 |
| invented nodes | 0 | — |

Against the floor: **+37.67 pp**, significant in every seed after correction, and — notably — across three seeds **not a single case was broken** that EXP-00 answered correctly. The gain is strictly additive.

### Per class, three-seed means

| Class | n | P | R | F1 |
|---|---:|---:|---:|---:|
| `LATE_REPLENISHMENT` | 13 | 1.000 | 0.718 | 0.835 |
| `REPLENISHMENT_FAILURE` | 20 | 0.714 | 1.000 | 0.833 |
| `DEMAND_SURGE_UNEXPLAINED` | 18 | 0.629 | 0.556 | 0.589 |
| `DEMAND_SURGE_PROMO` | 15 | 0.415 | 0.600 | 0.490 |
| `CHRONIC_UNDERSTOCK` | 12 | 0.330 | 0.611 | 0.427 |
| **`DEMAND_SURGE_WEATHER`** | 22 | **0.889** | **0.091** | **0.162** |

**Technical insight.** The class-level picture is where the interest lies, and it exposes a mechanism the headline conceals entirely.

`DEMAND_SURGE_WEATHER` records precision **0.889** with recall **0.091**: the model commits to weather almost never, and is usually right when it does. The reason is diagnosable from the prompt rather than speculative — the model is shown **absolute** rainfall with no indication of what is normal for that city. It therefore has no basis for deciding whether 6 mm is unusual, and sensibly declines to claim weather unless the figure is extreme. The labelling rule, by contrast, uses `precpt_z` normalised against that city's 90-day mean. This is the clearest single illustration in the study of why macro F1 and a per-class table must be reported beside accuracy: on accuracy alone, a class with 22 of 100 cases collapsing to F1 0.162 is invisible.

Accuracy also **degrades monotonically with depth** — 77.78% at one to two hops, 55.56% at three, 42.75% at four to six. Unstructured reasoning handles one-step inference well and deep chains badly. That gradient is the quantitative statement of the problem the rest of the thesis addresses.

ECE of 0.269 is the worst in the study, and the model is confidently wrong rather than diffidently wrong.

**Business insight.** A language model given only the operational record is right in about three cases in five, which is well above the floor and well below usable. More importantly its stated confidence is close to useless as a triage filter at this calibration, so it cannot be deployed unsupervised: there is no threshold at which its confident subset is reliable enough to answer automatically. The cost is \$0.05 per hundred cases and 20 seconds per case, so the obstacle is not economic.

## 5.5 EXP-02 — Similarity Retrieval

Three seeds, same prompt and system message as EXP-01, plus the five most similar labelled cases from a 20,001-case pool.

| Metric | Mean | sd |
|---|---:|---:|
| acc@1 | **75.67%** | 0.58 |
| acc@3 | **97.33%** | 1.53 |
| macro F1 | 0.754 | 0.002 |
| path F1 | 0.770 | 0.009 |
| exact match | **52.08%** | 0.90 |
| directional accuracy | 0.698 | 0.009 |
| hop completeness | 0.727 | 0.006 |
| ECE | 0.116 | 0.015 |
| invented nodes | 0 | — |

Against EXP-01: **+18.00 pp**, significant in every seed after Holm correction and surviving family-wise correction. This is the largest single improvement from any one component in the study.

### Where the gain comes from

Decomposing 300 paired case comparisons by class:

| Class | Fixed | Broken | Net |
|---|---:|---:|---:|
| **`DEMAND_SURGE_WEATHER`** | **41** | 2 | **+39** |
| `DEMAND_SURGE_PROMO` | 13 | 4 | +9 |
| `CHRONIC_UNDERSTOCK` | 9 | 2 | +7 |
| `REPLENISHMENT_FAILURE` | 5 | 1 | +4 |
| `LATE_REPLENISHMENT` | 3 | 4 | −1 |
| **`DEMAND_SURGE_UNEXPLAINED`** | 11 | **15** | **−4** |
| **Total** | **82** | **28** | **+54** |

**Technical insight — the gain is one class.** Weather alone accounts for **+39 of the +54 net**, with recall rising from 0.091 to **0.682** and F1 from 0.162 to 0.756, by far the largest movement anywhere in the study.

The mechanism is instructive and is *not* the obvious one. Retrieval does not supply the normalisation the model lacked — the neighbours do not tell it what counts as unusual rainfall for that city. It supplies five comparable cases whose **outcomes** show empirically what a rainfall figure of that magnitude did elsewhere. The model substitutes an empirical analogy for a statistic it was never given. That is a real capability and also a brittle one: it depends on the pool containing comparable cases, which the 20,001-case pool does and a sparse one would not.

**Technical insight — one class moves the other way, structurally.** `DEMAND_SURGE_UNEXPLAINED` breaks 15 cases against 11 fixed, and the three-hop band — where that class lives — falls to **48.15%**, below EXP-01's 55.56%. This is not noise but a structural consequence of the method. The residual class means *no driver was identified*, and every retrieved neighbour arrives **carrying a cause**. A method whose entire operation is "here is what similar cases looked like" supplies a context permanently full of explanations, which makes "nothing explains this one" the hardest conclusion for it to reach. Any retrieval-augmented method on a label space with a residual class should expect this.

**Technical insight — directional accuracy does not move.** 0.708 → 0.698, a change well inside the noise. Retrieval lifts label accuracy by 18 points and supplies a chain template to copy — which is why exact match jumps to 52.08%, the highest in the study — but it adds **nothing** to reasoning about causal order. That makes directional accuracy the metric the causal graph exists to move, and §5.8 shows that it does.

**Business insight.** EXP-02 is a serious competitor and must be treated as one. It is cheap, requires no ontology, no graph, no statistical estimation and no domain declaration, and it reaches three-quarters accuracy with perfect grounding, the best acc@3 in the study (97.33%) and respectable calibration. Its standard deviation of 0.58 also makes it the most stable generative condition. **Any claim for the proposed framework must be justified against this, not against the naive baseline** — and on Task A, §5.13 shows it cannot be.

## 5.6 EXP-03 and EXP-04 — Statistical Association and the Tautology Ceiling

| Metric | EXP-03 *(learned bins)* | EXP-04 *(rule's own bins — diagnostic)* |
|---|---:|---:|
| acc@1 | **91.00%** | **100.00%** |
| macro F1 | 0.906 | 1.000 |
| path F1 | 0.640 | 0.673 |
| exact match | **0.00%** | **0.00%** |
| directional accuracy | 0.875 | 0.969 |
| **hop completeness** | **0.050** | **0.050** |
| ECE | 0.094 | 0.001 |

EXP-03's accuracy by depth band is almost flat — 91.67% / 88.89% / 91.30% — which is itself diagnostic: a method genuinely reasoning over chains should find deep cases harder, and one recovering a rule should not care.

**Technical insight — the chain metrics are the finding.** EXP-03 names the cause more accurately than any other legitimate condition and reconstructs essentially nothing. Hop completeness of 0.050 means it recovers one gold intermediate node in twenty; exact match is zero across all 64 Task B cases. It produces **two-node stubs**: the root and the symptom, with the mechanism between them absent.

Its directional accuracy of 0.875 is consequently an artefact and must be read as one. A two-node chain contains exactly one adjacent pair, so getting the direction right is nearly free. **This is the clearest demonstration in the study that directional accuracy alone is gameable by predicting short chains, and that hop completeness is mandatory beside it.** A study reporting only path F1 and directional accuracy would have concluded that EXP-03 reconstructs chains competently.

**Technical insight — the diagnostic does its job.** EXP-04 scores 100.00% with ECE 0.001. Both numbers are arithmetic. Its value is in locating EXP-03: the gap from 91% to 100% is the distance between *learning* the rule's boundaries and *being given* them, and the gap from 79% to 91% is therefore not obviously a gap in reasoning ability. The diagnostic bounds the ceiling; it cannot partition a given score into rule-recovery and reasoning components, which is why the human annotation study is the study's highest-value outstanding work.

Note that EXP-04's hop completeness is also **0.050**. Perfect label accuracy buys no chain structure whatsoever. The two capabilities are not merely separable in principle; here they are separated completely.

**Business insight.** A planner receiving EXP-03's output learns *what* with high reliability and *why* not at all. For a system whose declared purpose is to route a case to the right process owner, a label without a chain is a partial answer — and for the six-hop feedback cases, where the actionable leverage point is the forecast parameter three steps upstream, a two-node stub names the symptom and the root and omits the leverage point entirely.

## 5.7 EXP-05 — Graph Traversal Without Generative Reasoning

Backward beam search over the full graph, path chosen by maximum accumulated edge weight. No model.

| Metric | Value |
|---|---:|
| acc@1 | 65.00% |
| macro F1 | 0.662 |
| path F1 | 0.748 |
| exact match | 17.19% |
| **directional accuracy** | **0.953** |
| hop completeness | 0.744 |
| ECE | 0.170 |
| near-tie cases decided | 2, **0.0%** correct |

**Technical insight.** Traversal alone has the **best causal ordering in the study** — 0.953, higher than the proposed framework's 0.901 — and respectable hop completeness at 0.744. Following maximum edge weight through a graph whose edges were all built under temporal precedence produces consistently and correctly ordered chains almost by construction.

What it cannot do is **discriminate among competing routes**. `DEMAND_SURGE_WEATHER` recall is **0.182**: the graph cannot tell which surge driver applies in a given case, because the three context edges into `DemandRateSurge` carry lifts of 1.119, 1.153 and 1.363, and those are population averages that say nothing whatever about whether it rained *here*. Maximum-weight traversal will therefore pick `HolidayEvent` over `PrecipitationAnomaly` on every case where both are active, regardless of the evidence, because 1.363 > 1.119.

The near-tie figure quantifies the limit exactly: on the 2 cases where the top two paths differ by less than 0.10 in accumulated weight, traversal is correct **0 times**. There is nothing in the method to break a tie with.

Accuracy by depth — 77.78% / 50.00% / 60.87% — shows it is weakest precisely on the three-hop residual band, for the same reason: the residual class requires ruling drivers *out*, and weights only rank them.

**Business insight.** A purely mechanical graph system is reliable about structure and unreliable about attribution — the exact mirror image of the statistical baseline, which is reliable about attribution and silent about structure. Neither is deployable alone, and the observation that their failure modes are complementary is what motivates the proposed design. It is also free: zero tokens, sub-millisecond latency.

## 5.8 EXP-06 — The Proposed Framework

EXP-05's retrieval, byte-identical, plus generative selection, explanation with edge citations, and permitted abstention.

| Metric | Mean | sd | Per seed (42 / 43 / 44) |
|---|---:|---:|---|
| acc@1 | **79.00%** | 2.00 | 81.00 / 77.00 / 79.00 |
| acc@3 | 93.00% | 0.00 | 93 / 93 / 93 |
| macro F1 | 0.793 | 0.017 | 0.810 / 0.776 / 0.793 |
| path F1 | **0.819** | 0.002 | 0.822 / 0.818 / 0.817 |
| exact match | 40.10% | 1.80 | 42.19 / 39.06 / 39.06 |
| directional accuracy | 0.901 | 0.024 | 0.875 / 0.922 / 0.906 |
| hop completeness | 0.726 | 0.008 | 0.727 / 0.733 / 0.717 |
| **ECE** | **0.028** | 0.015 | 0.013 / 0.043 / 0.028 |
| **grounding rate** | **1.000** | 0.000 | 1.000 / 1.000 / 1.000 |
| **invented nodes** | **0** | 0 | 0 / 0 / 0 |
| abstentions | 7 | 0 | 7 / 7 / 7 |
| near-tie cases | 40 | — | **82.5% correct** |

One figure in this table is a ceiling rather than a result. acc@3 is **93.00% and identical in all three seeds**, because the seven abstained cases emit no ranked list at all — so 93 is the maximum the framework can score on acc@3 while abstaining, and it reaches it. EXP-02 scores 97.33% on the same metric by never declining, and EXP-03 reaches 100.00%. acc@3 should therefore not be read as a comparison between these conditions.

### 5.8.1 Per class, three-seed means (Figure F3)

| Class | n | P | R | F1 |
|---|---:|---:|---:|---:|
| `LATE_REPLENISHMENT` | 13 | 1.000 | 1.000 | **1.000** |
| `REPLENISHMENT_FAILURE` | 20 | 1.000 | 1.000 | **1.000** |
| `DEMAND_SURGE_PROMO` | 15 | 0.735 | 0.978 | 0.839 |
| `DEMAND_SURGE_WEATHER` | 22 | 0.753 | 0.742 | 0.747 |
| `DEMAND_SURGE_UNEXPLAINED` | 18 | 0.944 | 0.611 | 0.742 |
| **`CHRONIC_UNDERSTOCK`** | 12 | 0.603 | **0.333** | **0.429** |

**Both supply-side classes are perfect and invariant across all three seeds.** This is the cleanest result in the study and it is attributable to a declared mechanism rather than to luck: the onset-hour signal that separates them is unambiguous, the system prompt states it explicitly (*"a store already empty when it opens did not sell out"*), and the graph gives each a dedicated route to the symptom through `OpenStockout`.

`DEMAND_SURGE_WEATHER` recall rises from traversal's **0.182** to **0.742** — the predicted mechanism, confirmed. The model reads the actual rainfall value for this case and breaks a tie that maximum-weight traversal cannot. This is precisely the capability the system prompt's first principle was written to elicit, and the near-tie figure corroborates it: on the 40 cases where the top two paths are within 0.10 in weight, EXP-06 is correct **82.5%** of the time against traversal's **0.0%**.

`DEMAND_SURGE_UNEXPLAINED` shows precision 0.944 against recall 0.611: when the framework concludes "no driver", it is almost always right, but it reaches that conclusion too rarely. Establishing a residual requires ruling every driver out, which is a harder inferential act than selecting one.

`CHRONIC_UNDERSTOCK` is the failure at F1 0.429, and §5.10.4 shows it to be a **retrieval** failure rather than a reasoning failure — and a recoverable one.

### 5.8.2 Failure taxonomy (Figure F4)

Each error is assigned the first applicable mode, so the counts partition a condition's errors. Seed 42:

| Condition | Errors | UNREACHABLE | RESIDUAL_MISS | ABSORBING | CONFUSION |
|---|---:|---:|---:|---:|---:|
| EXP-01 | 40 | 0 (0%) | 7 (18%) | 6 (15%) | **27 (68%)** |
| EXP-02 | 24 | 0 (0%) | 10 (42%) | 3 (12%) | 11 (46%) |
| EXP-03 | 9 | 0 (0%) | 2 (22%) | 2 (22%) | 5 (56%) |
| EXP-05 | 35 | 7 (20%) | 9 (26%) | 0 (0%) | 19 (54%) |
| **EXP-06** | **19** | **7 (37%)** | **7 (37%)** | 1 (5%) | **4 (21%)** |

**Technical insight.** The composition of EXP-06's errors differs qualitatively from every other condition's. Unreachable and residual-miss together account for **74%** of its errors, and only **21%** are the ordinary case of swapping one determinate class for another — against 68% for the unstructured model.

The framework therefore rarely mistakes one identifiable cause for another. It fails in two specific places: where the graph offers no route at all, and where the residual class demands ruling every driver out. Both are addressable, and neither is a reasoning deficiency. EXP-01's errors, by contrast, are predominantly confusions, which is a reasoning deficiency and is not addressable by engineering.

The top confusion for EXP-01 is `DEMAND_SURGE_WEATHER → DEMAND_SURGE_PROMO` (11 cases), and for EXP-05 the same confusion in 18 cases — both the signature of being unable to tell which surge driver applies. For EXP-06 no single confusion exceeds a handful.

## 5.9 Statistical Testing

### 5.9.1 Omnibus tests before any pairwise claim

An omnibus test is reported first, because claiming an individual pairwise difference among six conditions without one invites the multiplicity objection directly.

| Test | Measure | Statistic | df | p | Significant in |
|---|---|---:|---:|---:|---|
| **Cochran's Q** | binary correctness, 6 conditions, n=100 | **160.15** | 5 | 9.2 × 10⁻³³ | every seed |
| **Friedman** | per-case path F1, 6 conditions, n=64 | **159.00** | 5 | 1.6 × 10⁻³² | every seed |

(Seed-42 values; seed 43 gives Q = 158.22 and χ²_F = 163.38, seed 44 comparably.) The implementation was verified to reduce **exactly** to McNemar at *k* = 2 (Q = 12.800 by both routes).

### 5.9.2 Nemenyi post-hoc on chain quality (Figure F5)

Mean ranks over 64 Task B cases, critical difference **0.942** at α = 0.05 for *k* = 6, *n* = 64. Lower rank is better.

| Condition | Seed 42 | Seed 43 | Seed 44 |
|---|---:|---:|---:|
| **EXP-06** | **2.27** | **2.20** | **2.15** |
| EXP-02 | 2.60 | 2.64 | 2.74 |
| EXP-05 | 2.73 | 2.74 | 2.77 |
| EXP-03 | 3.77 | 3.74 | 3.73 |
| EXP-01 | 3.92 | 3.95 | 3.95 |
| EXP-00 | 5.70 | 5.73 | 5.66 |

**EXP-06 ranks first on chain reconstruction in all three seeds, and its rank advantage over EXP-03 (1.51, 1.55, 1.58) exceeds the critical difference of 0.942 in all three.** Under a post-hoc that controls error across all fifteen pairs simultaneously, the framework reconstructs chains significantly better than the statistical baseline.

This is the exact reversal of the Task A ranking, where EXP-03 leads by 12 points. The same two conditions, the same cases, opposite orderings on the two tasks — which is the quantitative form of the claim that the tasks measure different things.

Its advantage over EXP-02 (0.33–0.59) and EXP-05 (0.46–0.62) does **not** exceed the critical difference on the development half. On the confirmatory half the EXP-02 gap widens and becomes significant under the paired tests of §5.13.

### 5.9.3 The confirmatory family

Five comparisons registered in the experimental design before any model ran, Holm-corrected across the family, with each seed-combination scheme reported:

| Comparison | Mean Δ | Adj. worst | Adj. median | Adj. Fisher | Verdict |
|---|---:|---:|---:|---:|---|
| EXP-01 vs EXP-00 | **+37.67** | < 0.001 | < 0.001 | < 0.001 | **significant** |
| EXP-02 vs EXP-01 | **+18.00** | < 0.001 | < 0.001 | < 0.001 | **significant** |
| **EXP-06 vs EXP-05** | **+14.00** | < 0.05 | < 0.05 | < 0.05 | **significant** |
| EXP-06 vs EXP-02 | +3.33 | n.s. | n.s. | n.s. | not significant |
| **EXP-06 vs EXP-03** | **−12.00** | n.s. | **< 0.05** | **< 0.05** | **DISPUTED (2 / 3)** |

**The central positive claim.** Generative selection over **byte-identical retrieval** is worth **+14.00 pp**, significant in every seed and surviving family-wise correction, with roughly sixteen corrections against three regressions. Because EXP-05 and EXP-06 share the same graph, the same candidate paths in the same order and the same forty near-ties, the gain is attributable to selection alone and to nothing else. This is the cleanest ablation in the study and the thesis's strongest supported claim about the proposed method.

**The deficit against the statistical baseline, reported as disputed rather than null.** The comparison is significant under median-seed and Fisher combination and not under worst-seed. An earlier version of this analysis reported only the worst-seed scheme — the single one of three under which the deficit disappears — and that was corrected. Selecting the rule that makes an inconvenient result vanish is exactly the freedom family-wise correction exists to remove, so **the effect is treated as real and the exact p as unresolved at n = 100.** EXP-03 names root causes more accurately than the proposed framework.

**The comparison against similarity retrieval is not significant** on development (+3.33 pp), and §5.13 shows why: on the untouched half it is exactly zero.

### 5.9.4 The exploratory family

Seven comparisons arising from the results rather than the design, reported **uncorrected** and hypothesis-generating only:

| Comparison | Mean Δ | Schemes significant | Reading |
|---|---:|:---:|---|
| ABL-01 vs EXP-06 | **−40.33** | 3 / 3 | multi-hop is required |
| ABL-02 vs EXP-06 | −6.67 | 1 / 3 | two hops probably worse than three |
| ABL-03 vs EXP-06 | −2.33 | 0 / 3 | three hops suffice |
| ABL-06 vs EXP-06 | **+0.00** | 0 / 3 | weights contribute nothing |
| ABL-07 vs EXP-06 | +3.67 | 0 / 3 | abstention costs accuracy |
| EXP-06 vs EXP-01 | +21.33 | 3 / 3 | — |
| EXP-03 vs EXP-02 | +15.33 | 3 / 3 | — |

## 5.10 Ablations — What Each Component Contributes

Three seeds each, against EXP-06's 79.00% (**Figure F2**).

| Ablation | acc@1 | sd | Δ | path F1 | exact | dir | hop | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **EXP-06 baseline** | **79.00** | 2.00 | — | 0.819 | 40.10 | 0.901 | 0.726 | 0.028 |
| **ABL-01** `max_hops=1` | **38.67** | 1.53 | **−40.33** | 0.575 | **0.00** | 0.719 | 0.260 | 0.324 |
| ABL-02 `max_hops=2` | 72.33 | 2.31 | −6.67 | 0.781 | 19.27 | 0.813 | 0.659 | 0.104 |
| **ABL-03** `max_hops=3` | 76.67 | 3.21 | −2.33 | 0.816 | **42.19** | 0.896 | 0.712 | 0.050 |
| **ABL-06** uniform weights | **79.00** | **1.00** | **+0.00** | 0.810 | 39.58 | 0.828 | 0.698 | 0.068 |
| **ABL-07** abstention off | **82.67** | 3.06 | **+3.67** | 0.822 | 42.71 | 0.896 | 0.721 | 0.060 |

**Only ABL-01 is significant under all three seed-combination schemes.** The sole component whose removal measurably hurts is multi-hop depth. One qualification: ABL-02's −6.67 pp is significant under Fisher combination (p = 0.039) and not under worst-seed (p = 0.210) or median-seed (p = 0.109), so two hops should be read as *probably worse than three* rather than as a clean null. The remaining three ablations are significant under no scheme.

### 5.10.1 Multi-hop is required, and for a structural reason

At one hop accuracy collapses by **40.33 pp** and exact match falls to **zero** across all three seeds. The mechanism is not that shallow search finds worse paths — it is that **half the declared root causes become structurally unreachable**:

| Class | No path found at one hop | F1 at 1 hop | F1 at 5 hops |
|---|---:|---:|---:|
| **`REPLENISHMENT_FAILURE`** | **13 / 20 (65%)** | **0.032** | **1.000** |
| **`LATE_REPLENISHMENT`** | 6 / 13 (46%) | **0.000** | **1.000** |
| `CHRONIC_UNDERSTOCK` | 7 / 12 (58%) | 0.252 | 0.429 |
| `DEMAND_SURGE_WEATHER` | 0% | 0.419 | 0.747 |
| `DEMAND_SURGE_PROMO` | 0% | 0.726 | 0.839 |
| `DEMAND_SURGE_UNEXPLAINED` | 0% | **0.788** | 0.742 |

The last row is worth noting: `DEMAND_SURGE_UNEXPLAINED` is the one class that scores **better** at one hop (0.788) than at five (0.742). Its gold chain is three hops, but its root — `DemandRateSurge` — is reachable from the symptom in a single hop through the direct edge `e_004`, so one-hop search finds the correct root while having no competing routes available to mislead it. The deeper search gains alternatives it does not need. This also explains why ABL-01 scores **75.93%** on the three-hop band while scoring **13.89%** on the one-to-two-hop band where the supply-side classes live: the ablation does not degrade performance uniformly, it deletes the classes whose roots need two hops and leaves the directly-reachable ones intact.

Demand-side roots have a direct edge to the symptom (`e_004`, `e_012`); supply-side roots reach it only through `OpenStockout` (`e_009`, `e_010`, `e_011`), which is two hops minimum. `LATE_REPLENISHMENT` therefore falls from F1 1.000 to F1 **0.000** — not harder, *unreachable*.


**This argument is independent of model, prompt, seed and labelling rule.** It follows from the ontology's topology alone, which makes it the most robust finding in the thesis.

### 5.10.2 Depth saturates at three hops

Three hops matches five on accuracy within noise (76.67% vs 79.00%, −2.33 pp, significant under no scheme), **exceeds** it on exact match (42.19% vs 40.10%), and matches it on path F1 (0.816 vs 0.819), directional accuracy (0.896 vs 0.901) and hop completeness (0.712 vs 0.726). Beyond three hops, nothing improves on any metric.

**`max_hops = 3` is the defensible operating point.** It also coincides with a fallback registered in advance, which is worth stating because it means the conclusion was not reached by searching the depth parameter until a convenient answer appeared.

The caveat is specific: gold chains reach six nodes, and the feedback-loop cases are six hops deep. That three-hop search matches five-hop search on them indicates the framework is recovering those cases by a shorter route than the gold template, not that depth is irrelevant to the phenomenon.

### 5.10.3 The statistical weighting contributes nothing measurable

Flattening every estimated edge weight to 1.0 costs **exactly 0.00 pp** across three seeds, with the **lowest seed variance of any condition** (sd 1.00 against the baseline's 2.00). The conditional-lift estimation, the Fisher exact tests and the Benjamini–Hochberg correction do not improve path ranking at all.

This is coherent rather than damaging, and the explanation is checkable. The graph has **13 edges** and the ontology already constrains admissibility, so after case-conditional activation few competing paths remain for weights to discriminate between. Where competition does remain, **the model does the discriminating**: on the 40 near-tie cases the framework scores 82.5% and weight-following scores 0.0%. The framework's own system prompt anticipated this in writing — *"edge weights are population averages, not case evidence"* — and the ablation confirms that the model was in fact ignoring them in favour of case evidence, which is what it was instructed to do.

The weights are not therefore worthless. They justify **which edges exist** — each of the twelve estimated edges survived a Fisher test and BH correction at α = 0.05, and that is the claim that makes the graph defensible rather than hand-drawn. What they do not do is help rank the paths built from them. Chain metrics do degrade slightly (directional accuracy 0.901 → 0.828, hop completeness 0.726 → 0.698), so the honest statement is that weighting contributes nothing to label accuracy and a little to chain ordering, neither significantly.

### 5.10.4 Abstention costs accuracy and reveals a retrieval failure

Forcing an answer raises accuracy to **82.67%**, the highest of any condition in the study other than the rule-fitted baselines.

The seven abstentions per seed are not randomly distributed:

- all seven are cases where **retrieval found no path at all** — the model was never consulted, so the abstention is structural rather than a judgement;
- **all seven belong to `CHRONIC_UNDERSTOCK`**;
- falling back to unstructured reasoning answers **four of the seven correctly**, and the class's recall doubles.

**EXP-06's worst class is therefore a retrieval failure, not a reasoning failure, and it is recoverable.** The diagnosis is ontological: chronic understock is a persistent *state* rather than an event, and the graph offers it a single one-hop route (`e_012`, lift 1.194 — among the weakest in the graph) which often loses to a richer multi-hop path through `OpenStockout` or `EarlyDepletion`.

**Design recommendation, stated as the clearest engineering outcome of the study.** A hybrid that falls back to unstructured reasoning when retrieval finds no path scores **82.67%** instead of 79.00% and fixes the worst class. The trade-off is real and must be priced: calibration degrades (ECE 0.028 → 0.060), the ability to decline is lost entirely, and seed variance rises (sd 2.00 → 3.06). For a triage deployment the declining behaviour may be worth more than the 3.67 points; for a reporting deployment it is not.

## 5.11 Faithfulness, Calibration and Selective Prediction

### 5.11.1 Grounding

| Measure | EXP-06, all three seeds |
|---|---|
| Grounding rate | **1.000** |
| Invalid edge citations | **0** |
| Invented nodes | **0** |
| Cases fully grounded | **100%** |
| Total case-runs verified | **300** |

Every assertion cited a specific edge identifier from the supplied table and every citation resolved against the graph. The hold-out run reproduces this exactly (grounding rate 1.000, 0 invented nodes, 100% of cases fully grounded).

**Technical insight.** This is a stronger faithfulness result than any non-graph condition can produce, and the asymmetry is structural rather than a matter of degree. EXP-01 and EXP-02 also record zero invented nodes, but for them that is the *only* check available — there is no edge table to cite from, so there is nothing to verify beyond vocabulary membership. Supplying a citable evidence table is what converts faithfulness from an unfalsifiable claim into a measured quantity. A reader should note that the framework's 1.000 and the baselines' 0 invented nodes are not comparable numbers.

### 5.11.2 Counterfactual necessity

44 correctly answered cases, 100 suppressed steps, no model calls:

| Outcome | Steps | Share |
|---|---:|---:|
| CRITICAL | 85 | **85.0%** |
| REROUTED | 15 | 15.0% |
| **INERT** | **0** | **0.0%** |

**No step in any explanation was inert.** Every node the framework put in front of a reader was load-bearing: remove it and either the conclusion changes or the chain cannot be built at all.

By node type:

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

**Every rerouted step is `EarlyDepletion`, and all fifteen of them.** This is not noise; it is decision D-014. When the direct edge `DemandRateSurge → ExtendedStockout` (`e_004`) was added during graph construction, a surge gained a second route to the symptom, so suppressing `EarlyDepletion` leaves the conclusion reachable by the alternative. **The ablation recovered a design decision from the data without being told about it**, which is the strongest available evidence that the instrument measures what it claims to.

By position in the chain:

| Position | Steps | Critical |
|---|---:|---:|
| 0 (the root) | 44 | **100.0%** |
| 1 | 39 | 87.2% |
| 2 | 17 | 41.2% |

Roots are always necessary; intermediate steps nearer the symptom are likelier to have alternatives. That gradient is what a graph with deliberate redundancy should look like, and its presence is a further validity check on the instrument.

### 5.11.3 Calibration

| Condition | ECE (equal-width) | ECE (equal-mass) | Distinct confidence values |
|---|---:|---:|---:|
| **EXP-06** | **0.028** | **0.047** | 7–11 |
| EXP-03 | 0.094 | 0.087 | 98 |
| EXP-02 | 0.116 | 0.107 | 11 |
| EXP-05 | 0.170 | 0.211 | 28 |
| EXP-01 | 0.269 | 0.230 | 10 |

EXP-06 is the best-calibrated legitimate condition under **both** estimators, which matters because the model emits few distinct confidence values and the two estimators can therefore disagree: EXP-06's equal-mass figures are 0.010, 0.058 and 0.072 across the three seeds. The ranking is robust to the binning choice even though no single figure should be quoted as precise, and every calibration report carries its own granularity warning for this reason.

### 5.11.4 Selective prediction (Figure F7)

The confidence threshold is swept, the covered subset is chosen by EXP-06, and every baseline is re-scored on that same subset so the comparison stays paired at every threshold. Seed 42:

| Confidence ≥ | Coverage | **EXP-06** | EXP-03 | EXP-02 | EXP-01 |
|---|---:|---:|---:|---:|---:|
| 0.00 | 93% | 87.1% | **90.3%** | 75.3% | 59.1% |
| 0.85 | 73% | 89.0% | **90.4%** | 76.7% | 68.5% |
| **0.90** | **40%** | **92.5%** | 90.0% | 87.5% | 87.5% |

Across three seeds at confidence ≥ 0.90:

| Seed | n | EXP-06 | EXP-03 | Δ | AURC |
|---|---:|---:|---:|---:|---:|
| 42 | 40 | 92.5% | 90.0% | +2.5 | 0.076 |
| 43 | 36 | 94.4% | 91.7% | +2.8 | 0.092 |
| 44 | 40 | **97.5%** | 92.5% | **+5.0** | 0.065 |

The direction is the same in all three seeds and **the crossover is not statistically significant** — pooled, 9 fixes against 5 breaks, *p* = 0.424. The contribution is the **shape of the curve**, not the crossover.

That shape is captured by the Spearman correlation between threshold and accuracy on the covered subset:

| Condition | Seed 42 | Seed 43 | Seed 44 |
|---|---:|---:|---:|
| EXP-01 | +0.770 | +0.771 | +0.766 |
| **EXP-06** | +0.264 | +0.769 | +0.477 |
| EXP-02 | +0.264 | +0.465 | +0.370 |
| **EXP-03** | **−0.229** | **−0.190** | **−0.060** |

**EXP-03's correlation is negative in every seed.** Its accuracy does not improve where EXP-06 is confident: it is uniformly good and offers no signal about which of its own answers to trust. **A system with a flat risk–coverage curve cannot be deployed selectively at all, because no threshold buys anything.**

**The caveat that must be stated.** EXP-01's correlation is the highest of any condition (+0.77 in all three seeds), and EXP-01 has no special self-knowledge here — it is being scored on subsets *EXP-06* selected. That EXP-01 also improves steeply on those subsets means the confident subset is **easier for language-model methods generally**, not that EXP-06 has uniquely privileged insight into its own correctness.

The defensible claim is therefore narrower than "the framework knows when it is right":

> EXP-06's confidence separates cases that language-model reasoning handles well from those it does not, at a useful operating point — 36–40% coverage at 92–98% accuracy. EXP-03, though more accurate overall, provides no such separation: its accuracy is flat or declining across every threshold, so it cannot be operated selectively.

Stated that way it survives scrutiny. Stated as "we beat EXP-03" it does not, and that version is not claimed.

**Business insight.** This is the analysis that makes the framework deployable despite losing the headline accuracy comparison. A planning team does not need a system that answers everything; it needs one that answers a defined share reliably and routes the rest to a person. The framework supports that and the more accurate baseline does not.

## 5.12 Reproducibility and the Noise Floor (Figure F6)

Despite `temperature: 0.0` and an explicit per-call seed, the three runs of each generative condition disagree:

| Condition | acc@1 | sd | Range | Label unanimity |
|---|---:|---:|---:|---:|
| EXP-01 flat LLM | 57.67% | 2.08 | 4 pp | **62%** |
| EXP-02 vector RAG | 75.67% | 0.58 | 1 pp | 74% |
| EXP-06 proposed | 79.00% | 2.00 | 4 pp | 83% |
| ABL-01 single-hop | 38.67% | 1.53 | 3 pp | 76% |

Unanimity is the proportion of cases on which all three seeds emit the **same label**, computed over the cases where every seed produced one — 100 for EXP-01 and EXP-02, and 93 for EXP-06, which abstains on seven. Measured instead on all 100 cases, EXP-06's unanimity is 77%; the two denominators bracket the same conclusion.

**This sets a noise floor: any single-seed difference under about four percentage points cannot be claimed.** The floor is applied throughout this chapter and is the reason three seeds were run rather than one.

Two further observations are reportable in their own right.

**Retrieval stabilises the model.** EXP-02's standard deviation is 0.58 against EXP-01's 2.08 — a near-fourfold reduction — and its unanimity is higher. Supplying comparable cases constrains the model's output space, which reduces run-to-run variation as well as raising accuracy.

**Identical headline accuracy does not mean identical predictions.** EXP-02 seeds 42 and 43 both score exactly 76.00% while **disagreeing on 19 of 100 cases**, the errors cancelling exactly. A single-run comparison between two such configurations would be reporting an artefact of which run was executed, and this example is the clearest available demonstration of why.

**Instability tracks genuine ambiguity.** `REPLENISHMENT_FAILURE` never flips in any condition (per-class F1 sd 0.000); the demand-surge family accounts for most of the disagreement. The model is stable where the evidence is unambiguous, which is the pattern one would want.

## 5.13 Confirmatory Results on the Untouched Half

Every tuning decision in the study was made while observing the first hundred cases. The second hundred were reserved and touched by nothing but the majority-class baseline (21.50% over all 200). The headline comparison was then re-run there with every parameter frozen.

### Task A

| | Development | **Confirmatory** |
|---|---:|---:|
| EXP-06 | 79.00% | **76.00%** |
| EXP-02 | 75.67% | **76.00%** |
| Difference | +3.33 pp (n.s.) | **+0.00 pp**, 13 fixes / 13 breaks, *p* = 1 |

**Exactly tied, to the case.** The development advantage over similarity retrieval was noise, and the claim is withdrawn.

But the tie is not a null result in the sense of two systems behaving alike, and the depth decomposition shows why:

| Depth band | n | **EXP-06** | EXP-02 | Δ |
|---|---:|---:|---:|---:|
| 1–2 hops | 39 | 74.36% | **82.05%** | −7.69 |
| 3 hops | 17 | 35.29% | **58.82%** | −23.53 |
| **4–6 hops** | 44 | **93.18%** | 77.27% | **+15.91** |

**The two systems are tied overall and strongly non-tied within every band.** The framework wins deep cases by 16 points and loses shallow and residual cases. This is exactly the profile a multi-hop method should have, it reproduces the pattern first seen on development data in §5.1.3, and it is a far more useful finding for a practitioner than the headline tie: **the choice between these two systems should be made per case depth, not globally.**

### Task B

Both columns are seed 42, so the comparison is like for like. Across all three development seeds the path F1 delta is +0.044, +0.047 and +0.058, and the directional delta +0.172, +0.219 and +0.219 — so the development figures below are representative rather than the most favourable seed.

| Metric | Development (seed 42) | **Confirmatory (seed 42)** |
|---|---|---|
| path F1 | +0.044, *p* = 0.155 (n.s.) | **0.867 vs 0.758 = +0.109, *p* = 0.0017** |
| directional accuracy | +0.172, *p* = 0.0116 | **1.000 vs 0.639 = +0.361, *p* = 2.7 × 10⁻⁶** |
| hop completeness | 0.726 vs 0.727 (tied) | **0.821 vs 0.711** |
| path precision | — | 0.902 vs 0.820 |
| path recall | — | 0.850 vs 0.730 |
| exact match | 40.10% vs 52.08% | 49.18% vs 50.82% |
| grounding rate | 1.000 | **1.000**, 0 invented nodes |
| abstentions | 7 | 5 |

**The Task B advantage roughly doubles on data for which nothing was tuned, and the framework reaches directional accuracy of 1.000 — perfect causal ordering on all 61 cases.** On development, path F1 was not significant and hop completeness was a dead tie; on the confirmatory half both are clearly significant and the hop completeness gap is 11 points.

**Effects that survive or grow on held-out data are not artefacts of tuning.** Had the Task B advantage been a product of decisions made while watching the first hundred cases, it would have shrunk here. It did the opposite, in the same direction, on all four chain metrics simultaneously.

One figure moves the other way and is reported: exact match falls slightly behind EXP-02 (49.18% against 50.82%). Exact match is the metric most sensitive to template matching — EXP-02's whole method is copying a neighbour's chain — so this is consistent with §5.1.2 rather than in tension with the rest.

The hold-out per-class table also shows the framework's weakest class behaving as §5.10.4 predicts: `CHRONIC_UNDERSTOCK` recall 0.308, with five structural abstentions.

## 5.14 Efficiency

| Condition | acc@1 | Latency / case | Tokens / run | Cost / 100 cases |
|---|---:|---:|---:|---:|
| EXP-03 statistical | 91.00% | < 1 ms | 0 | \$0.00 |
| EXP-05 traversal | 65.00% | < 1 ms | 0 | \$0.00 |
| EXP-02 vector RAG | 75.67% | 17.34 s | 288,531 | ~\$0.05 |
| EXP-01 flat LLM | 57.67% | 19.78 s | 256,611 | ~\$0.05 |
| **EXP-06 proposed** | **79.00%** | 21.47 s | 270,139 | ~\$0.05 |

Study total: 26 generative runs, 2,600 model-scored cases, **6,874,707 tokens, \$1.27, zero run errors.**

**Technical insight.** The framework's latency is dominated entirely by the provider call: graph traversal contributes under a millisecond, so the 21.5 s is throttled free-tier provider latency and is not a property of the method. The deterministic conditions are free and instantaneous, which is a genuine operational argument in their favour that the accuracy table does not express — and in EXP-03's case an argument that must be weighed against producing no chain at all.

## 5.15 Figures and Tables

All figures are generated by `python -m src.reporting.figures` directly from `results/metrics/`, in monochrome with hatch fills at 45° and 135° so they survive grayscale printing, with no dual-axis plot anywhere, and written as both vector PDF for the thesis and PNG. A staleness detector flags any figure older than the metrics it draws from.

| Figure | Content | Section |
|---|---|---|
| **F1** | Task A accuracy against Task B chain quality, all conditions | §5.1, §5.16 |
| **F2** | Accuracy and chain quality against search depth (ABL-01/02/03 → EXP-06) | §5.10 |
| **F3** | Per-class F1 for EXP-06, three-seed means with spread | §5.8.1 |
| **F4** | Failure taxonomy — error composition by condition | §5.8.2 |
| **F5** | Critical-difference diagram, Nemenyi post-hoc on path F1 | §5.9.2 |
| **F6** | Seed variance and unanimity by condition | §5.12 |
| **F7** | Risk–coverage curves, EXP-06 against the baselines | §5.11.4 |

| Table | Content |
|---|---|
| **T1** | Master results, all conditions, all metrics |
| **T2** | Per-class precision, recall and F1 by condition |
| **T3** | Paired comparisons with bootstrap intervals and minimum detectable effects |
| **T4** | Ablation decomposition |
| **T5** | Seed variance and unanimity |
| **T6** | Faithfulness, calibration and abstention |
| **T7** | Development versus confirmatory comparison |

## 5.16 Discussion

### 5.16.1 What the evidence supports

- **Multi-hop traversal is necessary and three hops is sufficient.** One hop costs 40.33 pp because half the declared root causes become structurally unreachable — an argument that follows from the ontology's topology and is therefore independent of model, prompt, seed and labelling rule. Depth beyond three adds nothing on any metric.
- **Generative selection beats mechanical traversal by 14.00 pp** on byte-identical retrieval, significant in every seed and surviving family-wise correction. The mechanism is identified and corroborated: on the 40 near-tie cases the framework scores 82.5% against traversal's 0.0%, because it reads this case's evidence where traversal can only read population averages.
- **The framework reconstructs causal chains significantly better than every alternative on data nothing was tuned for.** Path F1 +0.109 (*p* = 0.0017), directional accuracy 1.000 against 0.639 (*p* = 2.7 × 10⁻⁶), hop completeness 0.821 against 0.711, and first rank of six under Nemenyi in all three development seeds.
- **Explanations are verifiably grounded and contain no decorative steps.** Zero invalid citations and zero invented nodes across 300 case-runs; 0% of 100 suppressed chain steps were inert.
- **Calibration is the best in the study under both binning schemes**, and it is informative enough to support selective operation at a usable coverage point.
- **The framework's advantage is concentrated in deep cases**, by +15.91 pp on the untouched half — which is precisely where a multi-hop method should win and where a similarity method should not.

### 5.16.2 What the evidence does not support

- **The framework does not attribute root causes more accurately than a statistical baseline fitted on the labelling rule's features.** It loses by 12 points, and that deficit is real if imprecisely quantified (DISPUTED, 2 of 3 schemes).
- **It does not beat similarity retrieval on root-cause accuracy.** +3.33 pp on development, **+0.00 pp** on the confirmatory half, 13 fixes against 13 breaks. The development claim is withdrawn.
- **Two of its own components contribute nothing measurable.** The statistically estimated edge weights are worth exactly 0.00 pp to ranking, and search depth beyond three hops is worth nothing on any metric.
- **Abstention is a cost, not a benefit, at the current operating point** — 3.67 pp, concentrated entirely in one class, and recoverable by a hybrid the study recommends over its own proposal.
- **No claim of model-independence is made**, and the capability ablation that would test it is unrun.

### 5.16.3 Threats to validity, and how each is handled

| Threat | Handling |
|---|---|
| Derived labels favour rule-recovery methods | quantified by the EXP-04 diagnostic (100% ceiling) and stated before every Task A figure; human study built but unrun |
| Gold chains are templates | dependence measured by `chain_given_label`; Task B claim narrowed to "conditional on the label" |
| Tuning on the evaluation set | reserved confirmatory half, opened once; where the halves disagree the development claim is withdrawn |
| Provider non-determinism | three seeds, measured 4 pp floor, no claim below it |
| Multiplicity | two-level Holm correction, pre-declared confirmatory and exploratory families fixed in code |
| Seed-combination cherry-picking | all three schemes reported; DISPUTED flag where they disagree |
| Nulls misread as absence of effect | minimum detectable effect reported beside every null |
| Figure staleness | automatic detector; no figure in this chapter predates its metrics |
| Ablations that do not fire | configuration-consumption guard; one such defect found, disclosed and fixed |

### 5.16.4 The synthesis

The value proposition of the proposed framework is **not more accurate attribution**. On root-cause accuracy it ties with a cheap similarity baseline and loses to a statistical baseline fitted on the labelling rule's own features.

It is **comparable attribution accompanied by a traceable, verifiable, correctly ordered causal chain that the more accurate baseline cannot produce at all.** Hop completeness 0.821 against 0.050 is a sixteen-fold difference that no amount of label inheritance explains, and it comes with perfect causal ordering, perfect edge grounding, no inert explanation steps, the best calibration in the study, and a risk–coverage curve that supports selective deployment where the competitor's flat curve does not.

For a diagnostic system whose purpose is to route a case to the right process owner with a reason they can inspect and contest, **the chain is the deliverable and the label alone is a partial answer.** The depth decomposition sharpens this into something directly actionable: on shallow cases, similarity retrieval is the better and cheaper choice; on the deep cases where the actionable leverage point lies several steps upstream of the symptom, the framework is better by sixteen points and is the only condition in the study that recovers the route.

---

# Chapter 6 — Conclusion

## 6.1 The Study, End to End

This work began with an ordinary operational problem and an awkward methodological one.

The operational problem was that retail monitoring systems report stockouts without explaining them, and the explanation a planner actually needs is several steps removed from the symptom. A shelf that empties at two in the afternoon has emptied for one of six reasons, each belonging to a different team, and a dashboard that counts the event tells nobody which.

The methodological problem was that nobody records root causes, so a system that produces them cannot be evaluated. Enterprise systems log the symptom precisely and the cause not at all. Annotating enough cases by hand to estimate causal structure from is prohibitive at any useful scale, and the alternative — a private label set created for a single study — is what has prevented this literature from accumulating.

**The study resolved the second problem before attempting the first**, because without it no claim about the method could have been evaluated. Stockout onset hour turns out to be bimodal: 7.8% of events begin at store opening and 28.5% in the late-afternoon rush, and the two peaks mean structurally different things, because a shelf empty at opening cannot have been emptied by that day's trading. That observation, combined with five further quantities measured relative to each store–product's own history, yields a deterministic labelling rule. Applied to 4.5 million records it produced **310,339 labelled disruptions** at zero annotation cost, from which a 200-case evaluation set was sampled stratified by cause and by chain depth, frozen, hash-locked, and guarded by an automated test. One third of the corpus requires four or more causal hops, and 11,303 cases exhibit a full six-hop censored-demand feedback loop — so the multi-hop premise is measured rather than assumed.

A causal graph was then constructed under three constraints applied in order: temporal precedence, a published and auditable ontology of twelve node types with four explicitly forbidden edges, and conditional lift with Fisher exact tests and Benjamini–Hochberg correction, estimated on a 40,000-case corpus deliberately containing ordinary days as well as failures so that the denominator was not selected away. Thirteen edges survived. One of them could not be estimated within a case because it spans a day boundary; it was retained at neutral weight and **marked as structural**, because severing the feedback loop would have removed the most interesting structure in the data and inventing a number for it would have been a fabrication.

Retrieval enumerates candidate chains backwards from the symptom, case-conditionally, with a cycle guard the ontology's deliberate loop requires. A gate was imposed before any prompt was written: if the correct root is not retrievable, no prompt recovers it. The gate first read 0.730, which led to the discovery that 32.5% of surge-driven stockouts had no path to the terminal at all; after the missing edge was added it read 0.910.

Only then does a language model participate, and it is given three jobs and no others: rank the candidate chains, explain the chosen one in business language citing verifiable edge identifiers, or decline. It is told explicitly that edge weights are population averages and say nothing about this case.

Seven conditions and five ablations were evaluated on identical cases, each differing from its neighbour by exactly one component, with generative conditions replicated three times.

**The results did not fall out as the proposal anticipated, and the study is more useful for it.**

The framework works where it was designed to. Generative selection over byte-identical retrieval is worth **fourteen percentage points**, significant in every seed, and the mechanism is identified: on the forty cases where the two best paths are effectively tied, the framework is right 82.5% of the time and weight-following is right never. Explanations are **perfectly grounded** — no invented node, no invalid citation, across three hundred case-runs. **Not one step of any produced chain was inert.** Calibration is the best in the study under either binning scheme. And on the hundred cases reserved from the outset, causal ordering is **perfect**.

It does not work where the benchmark's construction favours something else. A statistical model fitted on the labelling rule's own quantities names root causes **twelve points more accurately**, a deficit reported as disputed rather than resolved by choosing the one seed-combination scheme that made it vanish. Similarity retrieval — cheap, ontology-free, and a serious competitor rather than a strawman — matches the framework **exactly** on untouched data. And two components of the proposed design were found to contribute nothing at all: the statistically estimated edge weights, worth 0.00 pp, and search depth beyond three hops.

The study then did the thing that distinguishes a finding from an artefact. It reserved half the benchmark, tuned nothing for it, opened it once, and re-ran. The Task A advantage over retrieval **vanished to the case** — thirteen fixes, thirteen breaks, *p* = 1. The Task B advantage **doubled**: path F1 +0.109, directional accuracy 1.000 against 0.639, hop completeness 0.821 against 0.711, all four chain metrics moving in the same direction at once.

That asymmetry is the study's answer. **The framework's contribution is not attribution accuracy but explanation quality**, and the confirmatory half says so more clearly than the development half did. The depth decomposition says it more usefully still: the overall tie conceals the framework winning deep cases by sixteen points and losing shallow ones, which is exactly the profile a multi-hop method should have and a directly actionable finding for anyone deploying either system.

## 6.2 Contribution to Knowledge

### 6.2.1 A reproducible benchmark derived from operational records

Prior work in supply chain root-cause analysis evaluates on private data with bespoke labels. This study derives labels from the temporal signature of failure itself, on a public dataset, by a documented and pre-registered rule: **310,339 labelled cases** at a scale manual annotation cannot reach, with a frozen, hash-verified 200-case evaluation set (`bfeb38a57954b3db`) that another researcher can obtain and reuse, and nine automated integrity checks that fail if the set changes.

The method is not specific to stockouts. Any operational failure whose **timing carries information about its cause** admits the same treatment, and the ingredients — an entity-relative anomaly definition, a small set of measured quantities, a deterministic rule with pre-registered thresholds, and a retained residual class — transfer directly.

### 6.2.2 A demonstration that label accuracy and chain quality are separable, and that the separation matters

The most accurate condition at naming causes produces hop completeness of **0.050** — two-node stubs with the mechanism absent — while the framework produces **0.821** on held-out data. Perfect label accuracy (EXP-04) buys hop completeness of 0.050 as well, so the two capabilities are not merely separable in principle; here they are separated completely.

The practical consequence is that **optimising a system for label accuracy does not deliver chain quality as a side effect**, and a literature that measures only the first cannot notice. The study also shows that directional accuracy alone is **gameable by predicting short chains** — a two-node chain scores 0.875 on direction while recovering 5% of the actual chain — which makes hop completeness a mandatory companion metric rather than an optional one.

### 6.2.3 Per-claim verification as an alternative to plausibility rating

Explanations were held to an automatic check that every cited edge exists in the graph and every named node lies in the declared vocabulary, with violations recorded as prediction errors rather than exceptions so that fabrication stayed measurable. Across 300 case-runs the violation count was **zero**, and the hold-out run reproduced it exactly.

This demonstrates that generative diagnosis can be **constrained to verifiable assertion** rather than evaluated on whether a reader finds it convincing. The study is also explicit about the asymmetry this creates: the non-graph conditions also record zero invented nodes, but for them vocabulary membership is the *only* available check, because there is no evidence table to cite from. Supplying a citable table is what converts faithfulness from an unfalsifiable claim into a measured quantity.

### 6.2.4 Counterfactual necessity as an explainability metric

Suppressing each explanation step and re-running retrieval tests whether the step **carries** the conclusion — a question the literature's plausibility ratings cannot ask. The instrument requires no human raters and no model calls, which also means it is cheap and repeatable, and it generalises to any system producing structured explanations over a graph.

It found **no inert step** in 100 suppressions, and it independently recovered a design decision from the data: every one of the fifteen rerouted steps is `EarlyDepletion`, because an edge added during construction gave demand surges a second route to the symptom. An instrument that rediscovers a known fact it was not told about is an instrument that is measuring something real.

### 6.2.5 A diagnostic for derived-label circularity

Benchmarks with rule-derived labels are increasingly common across machine learning, and they systematically favour methods fitted on the rule's features — usually invisibly. Fitting an estimator on those features at **the rule's own thresholds** establishes the tautology ceiling explicitly: here **100%**.

Any benchmark of this kind can be characterised the same way, and the characterisation changes how its results should be read. In this study it is what licenses the statement that EXP-03's 91% is *a rule-recovery model recovering the rule* rather than evidence that statistical association reasons better than causal retrieval.

### 6.2.6 Quantified non-determinism at temperature zero, with a reporting protocol

Three runs of the same condition with `temperature: 0.0` and an explicit per-call seed agree on **62–83%** of cases. This establishes a **four percentage point noise floor** below which no single-seed claim is admissible, and it is applied throughout the study rather than noted and forgotten.

Two sub-findings have independent value. **Retrieval reduces the instability** — standard deviation 2.08 to 0.58, a near-fourfold reduction. And **identical headline accuracy can conceal nineteen disagreeing cases**, which is the clearest available demonstration that a single-run comparison between two configurations may be reporting nothing but which run was executed.

### 6.2.7 Component decomposition, including negative results

Five ablations price each component: graph structure 40.33 pp, generative selection 14.00 pp, depth beyond three hops nothing, estimated edge weights exactly nothing, abstention −3.67 pp.

Each was pre-committed to be reported whichever way it fell, and the two nulls are reported with their explanations rather than their excuses. The weighting null in particular is coherent: with thirteen edges and an ontology that already constrains admissibility, few competing paths remain for weights to discriminate between, and where competition remains the **model** does the discriminating. The weights still justify which edges exist — the claim that makes the graph defensible rather than hand-drawn — and that is a different contribution from path ranking.

A practitioner building such a system needs exactly this decomposition, and a literature that reports only successes cannot supply it.

### 6.2.8 A deployment framing: selective prediction for causal diagnosis

Reporting accuracy against coverage, with the covered subset chosen by the framework and every baseline re-scored on that same subset, shows that the framework answers **36–40% of cases at 92–98% accuracy** while the more accurate statistical baseline has a **flat or negatively sloped** risk–coverage curve and cannot be operated selectively at any threshold.

The study states the defensible version of this claim and the overstated version that does not survive scrutiny, because the unstructured condition shows the steepest threshold–accuracy correlation of any condition on the same subsets — which means part of the effect is case difficulty rather than self-knowledge. Distinguishing the two is itself a methodological contribution to how such claims should be reported.

## 6.3 Answers to the Research Questions

### RQ1 — Ground truth and graph construction

> *To what extent can root-cause labels and multi-step causal chains be derived directly from operational records using the temporal characteristics of failure, and how closely do these derived labels agree with independent expert judgement?*

**Answered in part. The first half affirmatively and with substantial evidence; the second half not at all.**

**RQ1a — derivation at scale: yes.** Onset hour, out-of-stock duration, entity-relative selling rate, city-relative precipitation, seven-day recurrence and the previous day's suppression yield six classes over **310,339 cases** from 4.5 million rows. The distribution satisfies every criterion declared before the sensitivity analysis: no attributable class below 5%, a residual of 11.77% inside the declared 10–25% band, and a majority floor of 26.64% well below the 60% ceiling. Chain depth is genuinely multi-hop — 33.54% of cases require four or more hops, and 11,303 exhibit the full six-hop feedback loop.

**RQ1b — the graph supports diagnosis: yes.** Thirteen edges survived temporal, ontological and statistical filtering, each with an effect size, a Katz confidence interval, a BH-adjusted p-value and a support count. Retrieval recall at ten is **0.910**, and it is **identical with and without the fan-out cap**, which establishes that the remaining 9% ceiling belongs to the ontology rather than to the engineering — a distinction that matters because the two have different remedies.

**RQ1c — agreement with expert judgement: unanswered.** The annotation instrument is built — 50 cases stratified by class, a 10-case pilot, the labelling rule's inputs withheld from the annotator with the withholding enforced by assertion, Cohen's κ and a ranking re-score specified, and both outcomes pre-committed — but the study is not run, and ethics confirmation (Gate 0) is outstanding.

Until it is run, the derived labels are **internally consistent and externally unvalidated**, and every Task A comparison in this thesis must be read as measuring recovery of the labelling rule rather than causal reasoning. **This is the study's largest outstanding threat to validity**, and it is stated here as such rather than relegated to future work. The study's response is not to assert that the threat is small but to measure the ceiling it imposes (contribution 6.2.5) and to build the instrument that would resolve it.

### RQ2 — Multi-hop reasoning performance

> *Does multi-hop reasoning over a temporally and statistically constrained causal knowledge graph identify root causes and reconstruct causal chains more accurately than a majority-class baseline, an unstructured language model, similarity-based retrieval, statistical association alone, and graph traversal without generative reasoning?*

**Answered, with a split verdict that depends on which of the two tasks is asked about.**

**On root-cause localisation — three yes and two no.**

| Against | Δ | Verdict |
|---|---:|---|
| EXP-00 majority class | +59.00 pp | **yes**, decisively |
| EXP-01 unstructured model | +21.33 pp | **yes**, significant in every seed |
| EXP-05 maximum-weight traversal | **+14.00 pp** | **yes**, significant in every seed, survives family correction |
| EXP-02 similarity retrieval | +3.33 dev / **+0.00 confirmatory** | **no** — indistinguishable |
| EXP-03 statistical association | **−12.00 pp** | **no** — the framework loses |

The EXP-05 comparison is the one that carries a claim about the method, because retrieval is byte-identical between the two conditions and the difference is therefore attributable to generative selection alone. The mechanism is corroborated independently: on the forty near-tie cases the framework scores 82.5% and traversal 0.0%, and `DEMAND_SURGE_WEATHER` recall rises from 0.182 to 0.742.

The EXP-03 deficit is real. It survives as **disputed rather than null** under family-wise correction, and §5.1.1 locates it: EXP-03 is fitted on the labelling rule's quantities and the rule-recovery ceiling is 100%, so the twelve points are not obviously twelve points of reasoning ability. That interpretation is *plausible and unproven*, and only the annotation study can settle it.

**On chain reconstruction — the ranking reverses and the framework wins.**

Under Friedman with Nemenyi post-hoc on per-case path F1, the framework ranks **first of six in all three seeds**, and its rank advantage over the statistical baseline (1.51–1.58) exceeds the critical difference of 0.942 in all three. On the untouched confirmatory half it exceeds similarity retrieval on path F1 (+0.109, *p* = 0.0017), on directional accuracy (**1.000** against 0.639, *p* = 2.7 × 10⁻⁶) and on hop completeness (0.821 against 0.711). The statistical baseline produces hop completeness of 0.050 and exact match of zero, so on this task it is not a competitor at all.

**RQ2c — multi-hop is necessary, and three hops suffice.** Restricting search to one hop costs **40.33 pp** because half the declared root causes become structurally unreachable: 65% of `REPLENISHMENT_FAILURE`, 58% of `CHRONIC_UNDERSTOCK` and 46% of `LATE_REPLENISHMENT` cases retrieve no path at all, and `LATE_REPLENISHMENT` F1 falls from 1.000 to **0.000**. Demand-side roots have a direct edge to the symptom and supply-side roots do not. **This argument follows from the ontology's topology and is therefore independent of model, prompt, seed and labelling rule**, which makes it the most robust finding in the thesis. Depth beyond three hops improves nothing on any metric.

**RQ2d — two components do not earn their place.** The statistically estimated edge weights are worth exactly **0.00 pp**, and search depth beyond three hops nothing. Both nulls are reported with their explanations and both are specific to a thirteen-edge graph.

### RQ3 — Explanation faithfulness and self-assessment

> *To what degree are generated explanations grounded in verifiable graph evidence rather than fabricated, is stated confidence calibrated against actual accuracy, and does the system correctly withhold judgement on cases that cannot be attributed to an identifiable cause?*

**Answered affirmatively on grounding and necessity, affirmatively with a qualification on calibration, and affirmatively in mechanism but at a measured cost on abstention.**

**RQ3a — grounding: zero fabrication.** Grounding rate **1.000** in every seed; **zero** invalid edge citations and **zero** invented nodes across 300 case-runs; 100% of cases fully grounded, reproduced exactly on the hold-out. Explanations are grounded rather than fabricated.

**RQ3b — necessity: no decorative steps.** **0%** of 100 suppressed chain steps were inert; 85% critical, 15% rerouted. Every node the framework put in front of a reader was load-bearing. The rerouted 15% are all `EarlyDepletion` and are explained by a known design decision the instrument rediscovered unprompted, and the position gradient (100% / 87.2% / 41.2% critical by depth) is what a graph with deliberate redundancy should produce.

**RQ3c — calibration: yes, with a stated qualification.** ECE **0.028** equal-width across three seeds, the best of any condition, and the ranking is **robust to the binning choice** — 0.047 against EXP-03's 0.087 under equal-mass binning. The qualification is that confidence is self-reported on a scale taking only seven to eleven distinct values per run, so the two estimators can disagree materially (0.010, 0.058, 0.072 across seeds) and no single figure should be quoted as precise. The ranking survives that disagreement; the precision does not.

Calibration is then shown to be *useful* rather than merely good: the framework answers 36–40% of cases at 92–98% accuracy at confidence ≥ 0.90, while the more accurate baseline's risk–coverage curve is flat or negatively sloped in all three seeds and therefore supports no selective operation at all.

**RQ3d — abstention: correct in mechanism, at a price.** The system withholds judgement on seven cases per seed, and all seven are cases where retrieval found no path — so the abstention is structurally honest rather than a hedge. But **all seven belong to a single class**, and forcing an answer **raises** accuracy by 3.67 pp while fixing four of the seven.

Abstention is therefore a genuine trade-off and the study prices it: 3.67 points of accuracy and the recall of the worst class, against calibration (ECE 0.028 → 0.060), stability (sd 2.00 → 3.06) and the ability to route low-evidence cases to a person. A further limitation must be stated: the evaluation set contains no `AMBIGUOUS` cases by construction, so abstention **precision is zero by definition and recall undefined**. The abstention evaluation is incomplete until the reserved 41,400-case ambiguous set is run.

### RQ4 — Transferability of learned causal structure

> *Does causal structure learned from one set of retail locations and one time period remain valid when applied to locations and periods excluded from construction, and which components require adaptation when applied to a structurally different supply chain network?*

**Partially answered. The spatial and temporal forms are implemented and underpowered; the structural form is out of scope; and a stronger form of transfer was demonstrated incidentally.**

**RQ4a and RQ4b — implemented, descriptive only.** Graphs were built on **29,121** held-in cases for the spatial split (cities 1–12 of 18) and **27,265** for the temporal split (days 1–60 of 90), with the split applied **before** any activation threshold is fitted, so no held-out data influences the learned boundaries. A leak of exactly this kind was found during implementation and fixed. The registered analysis plan itself states that these conditions are **underpowered for significance and will be reported descriptively**, and that commitment is honoured rather than quietly converted into a significance claim.

**RQ4c — demonstrated, and more informative than the registered form.** A stronger kind of transfer was shown incidentally and matters more for the thesis's claims: the framework's chain-quality advantage **grew** on a hundred evaluation cases reserved from the outset, for which no parameter was tuned. Path F1 moved from a non-significant +0.044 to a significant +0.109; directional accuracy from +0.172 to +0.361; hop completeness from a dead tie to a 11-point gap. Effects that strengthen on untouched data are not artefacts of tuning. The depth decomposition of that half is also where the framework's profile is clearest: +15.91 pp on four-to-six-hop cases.

**RQ4d — out of scope, and stated as such.** The structurally different network is not addressed. It requires a dataset this study rejected on criteria declared before inspection — the available supplier-network data records 17,474 edges with no hour-by-hour symptom, so the stockout itself would have to be inferred before any cause could be attributed — plus its own labelling rule, its own ontology and its own graph. That is a second study, not a transfer of this one. It is recorded as decision D-017, and **RQ4 is therefore answered in its spatial, temporal and confirmatory forms only.**

## 6.4 Practical Implications

Five recommendations a practitioner could act on, each supported by a measurement in Chapter 5 rather than by the general argument of the thesis.

**1. Choose the method by case depth, not globally.** On the untouched half, similarity retrieval wins shallow cases (82.05% against 74.36% at one to two hops) and the framework wins deep ones (93.18% against 77.27% at four to six). The overall tie conceals a sixteen-point swing. A production system should route by expected chain depth and use both.

**2. Operate at three hops.** Five hops costs search effort for no measurable gain on any metric; three matches or exceeds it on exact match, path F1, directional accuracy and hop completeness.

**3. Add an unstructured fallback for no-path cases.** This is the single clearest engineering outcome of the study: 82.67% instead of 79.00%, with the recall of the worst class doubled. Price the trade-off explicitly — calibration degrades and the ability to decline is lost — and decide by deployment mode.

**4. Deploy as triage, with the threshold fixed in advance.** At confidence ≥ 0.90 the framework answers 36–40% of cases at 92–98% accuracy. Fix that threshold on a held-out set before deployment rather than reading it off the curve, which is what this study did and which is why §5.11.4 lists it as a limitation.

**5. Do not trust an accuracy figure without a floor, a noise estimate and a chain metric.** The floor here is 20%. The noise floor is 4 pp. And a condition can reach 91% accuracy while recovering 5% of the causal chain. Any one of the three omitted would have made the study's results look materially different from what they are.

## 6.5 Limitations Recapitulated

The limitations stated in §3.7 are not resolved by the results and are restated here so the conclusions are read against them: the derived labels are unvalidated against human judgement; gold chains are four templates, making Task B conditional on Task A; the evaluation rests on 100 development and 100 confirmatory cases with Task B on 64 and 61; the confirmatory half was run at one seed; all generative results use one model through one provider; confidence is self-reported on a 7–11 value scale; abstention is evaluated against a set with nothing to abstain on; both null results are specific to a thirteen-edge graph; RQ4 is answered in two of its three forms; and every causal claim in this thesis is associational, constrained by temporal precedence and a declared ontology but not identified.

## 6.6 Future Recommendations

Ten recommendations, ordered by value rather than by effort.

### 1. Complete the human annotation study

**This is the single highest-value next action**, because it is the only thing that can determine whether the statistical baseline's twelve-point advantage reflects genuine reasoning or rule recovery — and that question conditions the interpretation of every Task A figure in the thesis.

The instrument exists and is designed so its outcome cannot be steered: fifty cases stratified by class, a ten-case pilot for protocol refinement, the labelling rule's input quantities withheld from the annotator with the withholding enforced by an assertion in code, Cohen's κ and a ranking re-score specified in advance, and both outcomes pre-committed in `docs/ANNOTATION_PROTOCOL.md`. Ethics confirmation (Gate 0) is the only prerequisite.

The prediction, stated in advance: **the gap narrows substantially**, because a human annotator shown the record but not the rule's quantities will disagree with the rule on exactly the cases where the rule is a convention rather than a measurement — principally the boundary between `CHRONIC_UNDERSTOCK` and the residual class. If the gap does not narrow, the framework's Task A deficit should be accepted as genuine and reported as such.

### 2. Extend annotation to chains

Gold chains are four templates covering all Task B cases, so naming the label supplies the chain by lookup and Task B is not independent of Task A. Human-annotated chains would make it independent, and the annotation sheet already carries the column. Even fifty annotated chains would allow the conditional analysis of §5.1.2 to be replaced by a direct one.

### 3. Build and evaluate the hybrid as a named condition

Falling back to unstructured reasoning when retrieval finds no path scores 82.67% instead of 79.00% and doubles the recall of the worst class. It deserves evaluation as a first-class condition with its own three seeds, its calibration cost measured rather than inferred, and its behaviour on the ambiguous set tested — because the hybrid's whole mechanism is to answer cases the framework would have declined, and the ambiguous set is where declining is correct.

### 4. Adopt three hops as the operating point and re-examine the depth null on a richer graph

The depth saturation is clear on this graph. It is also a statement about a thirteen-edge ontology, and the gold chains reach six nodes — so the fact that three-hop search matches five-hop search indicates the framework recovers deep cases by a shorter route than the gold template. Whether that remains true with a richer ontology is an open and answerable question.

### 5. Reconsider the edge weighting, or restrict its claimed role

Estimated weights contribute exactly nothing to path ranking. Either the graph needs enough competing paths for weights to discriminate between — which means a richer ontology — or the weighting machinery's role should be explicitly restricted to **deciding which edges exist**, which it does do and which is what makes the graph defensible rather than hand-drawn. The current presentation implies a ranking role the evidence does not support, and this should be corrected in any future version of the design.

### 6. Address the chronic-understock gap ontologically

The failure is a retrieval failure: a persistent *state* with a single weak one-hop route (`e_012`, lift 1.194) that loses to richer multi-hop alternatives. The remedy is therefore ontological rather than generative — additional intermediate nodes representing sustained under-allocation, or a mechanism that allows a state node to compete with an event chain on something other than accumulated lift. No amount of prompt engineering will fix a class whose root is not retrieved.

### 7. Test model dependence

All results use one small open-weight model. ABL-08 is implemented, uses the same family, the same API and the same prompt so the comparison isolates capability, and is unrun. It would determine whether the Task A deficit against the statistical baseline reflects model capability or framework design — which is the second-most consequential open question after the annotation study.

### 8. Report a noise floor as standard practice

Three runs at `temperature: 0.0` agreed on 62–83% of cases, and two runs of the same condition scored identically while disagreeing on nineteen cases. Any study reporting language-model results on a fixed benchmark should measure and report this floor and should refuse claims smaller than it. This is a recommendation to the field rather than to the project.

### 9. Complete the transfer conditions and report them descriptively

EXP-07 and EXP-08 are implemented, their graphs are built, and the registered analysis already states they cannot reach significance at this sample size. Running and reporting them descriptively is better than omitting them, and the leak fix of §4.8.4 means the figures would now be honest. The ambiguous-set abstention evaluation belongs in the same batch, since it is the only way to make abstention precision and recall interpretable.

### 10. Evaluate deployment as triage with a pre-fixed threshold

The risk–coverage analysis suggests the realistic deployment answers a confident subset and routes the rest to a person. Converting that observation into a deployable specification requires choosing the operating point on a held-out set with the threshold **fixed in advance** — the study chose 0.90 after seeing the curve and says so. A properly pre-registered threshold, plus a measurement of what the routed-away cases cost a planning team in time, would turn the analysis into an operational recommendation rather than a property of a curve.

## 6.7 Closing

The thesis set out to build a generative system that explains supply chain disruptions, and found that the harder and more interesting problem was establishing what a correct explanation is.

What it delivers is a benchmark another researcher can reproduce from public data, a framework that reconstructs verifiable multi-step causal chains better than any alternative tested on data nothing was tuned for, three measurement instruments that generalise beyond this domain, and an honest account of where the method loses — including two of its own components that do not earn their place, a headline comparison it does not win, and a hybrid design the evidence prefers to the one proposed.

The most useful single sentence in it is probably the one the results forced rather than the one the proposal anticipated: **a system can name the cause accurately and explain nothing, or explain faithfully and name the cause no better than a cheap alternative, and which of those a practitioner needs depends on whether the output is going into a report or into somebody's hands.**
