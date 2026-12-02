# Thesis Framework

**Prepared:** 25 September 2026
**Status:** Data profiling, validation and pre-registration complete; experiments pending
**All figures are measured from the actual dataset, not estimated.**
**All design parameters are frozen — see `docs/DECISION_LOG.md` (D-001 … D-011).**

---

## Contents

1. [Thesis Title](#1-thesis-title)
2. [Problem Statement](#2-problem-statement)
3. [Research Questions](#3-research-questions)
4. [Aim and Objectives](#4-aim-and-objectives)
5. [Significance of the Study](#5-significance-of-the-study)
6. [Novelty of the Study](#6-novelty-of-the-study)
7. [Scope of the Study](#7-scope-of-the-study)
8. [Methodology Design](#8-methodology-design)
9. [Experimental Design](#9-experimental-design)
10. [Expected Outcomes](#10-expected-outcomes)
11. [Pre-Registration Record](#11-pre-registration-record)

---

## 1. Thesis Title

### Primary title

> **GenAI-Based Multi-Hop Root Cause Analysis for Supply Chain Disruptions**

### With subtitle (recommended for the cover)

> **GenAI-Based Multi-Hop Root Cause Analysis for Supply Chain Disruptions:**
> *Deriving Ground Truth and Evidence-Grounded Explanations for Retail Stockout Diagnosis*

**Why this form.** The primary title is retained exactly as submitted and approved, so the topic remains recognisable to the examination board. The subtitle narrows it honestly to what is actually delivered: a derived benchmark, and explanations that can be verified rather than merely read.

---

## 2. Problem Statement

Supply chain monitoring systems report symptoms, not causes. A planner receives a notification that a store has run out of stock, but not whether the delivery failed, whether it arrived late, whether demand unexpectedly surged, or whether an earlier ordering decision was already too conservative. Each requires a different corrective action, and choosing wrongly leaves the underlying fault in place while the disruption repeats.

The difficulty is that the actionable cause is frequently several steps removed from the visible symptom. A stockout may originate in a weather event, propagate through elevated demand, early shelf depletion and suppressed sales records, and re-emerge the following day as an under-sized replenishment order. Each intermediate step appears unremarkable in isolation; the fault becomes visible only when the chain is reconstructed.

Two obstacles have prevented this from being addressed.

**First, there is no established ground truth.** Evaluating whether a diagnostic system identified the correct cause requires knowing the correct cause. In supply chain research this has meant manual expert labelling of small case sets, proprietary data that cannot be shared, or synthetic scenarios. No public benchmark of labelled multi-step disruption cases exists, so competing methods cannot be compared on equal terms.

**Second, generative AI introduces a largely unmeasured risk.** Large language models produce fluent, confident explanations irrespective of whether supporting evidence exists. An explanation that sounds authoritative but was fabricated is more dangerous than no explanation, because it is actionable and wrong. Applications of language models to supply chain problems predominantly report accuracy; whether the explanation is grounded in real evidence is rarely measured.

This research addresses both. It derives root-cause labels directly from operational data at a scale manual annotation cannot reach, and constructs a reasoning framework in which every generated claim must cite verifiable evidence, making fabrication automatically detectable.

---

## 3. Research Questions

**RQ1 — Ground truth and graph construction**
To what extent can root-cause labels and multi-step causal chains for retail stockouts be derived directly from operational records using the temporal characteristics of failure, and how closely do these derived labels agree with independent expert judgement?

**RQ2 — Multi-hop reasoning performance**
Does multi-hop reasoning over a temporally and statistically constrained causal knowledge graph identify root causes and reconstruct causal chains more accurately than a majority-class baseline, an unstructured language model, similarity-based retrieval, statistical association alone, and graph traversal without generative reasoning?

**RQ3 — Explanation faithfulness and self-assessment**
To what degree are generated explanations grounded in verifiable graph evidence rather than fabricated, is stated confidence calibrated against actual accuracy, and does the system correctly withhold judgement on cases that cannot be attributed to an identifiable cause?

**RQ4 — Transferability of learned causal structure**
Does causal structure learned from one set of retail locations and one time period remain valid when applied to locations and periods excluded from construction, and which components require adaptation when applied to a structurally different supply chain network?

---

## 4. Aim and Objectives

### Aim

To develop and empirically evaluate a generative-AI framework that reconstructs multi-step causal chains underlying retail supply chain disruptions, produces explanations grounded in verifiable evidence, and withholds judgement where evidence is insufficient — supported by a reproducible benchmark derived from operational data rather than manual annotation.

### Objectives

**Objective 1 — Establish the research gap**
Critically review existing work on generative AI, knowledge graphs, causal reasoning and root cause analysis in supply chain management, establishing the limits of current approaches in reconstructing causal chains, evaluating explanation reliability, and testing transferability. *(Context for all RQs)*

**Objective 2 — Construct a derived ground-truth benchmark**
Develop and validate a method for deriving root-cause labels from the temporal characteristics of stockout events, producing a labelled corpus at a scale unattainable through manual annotation, and validate a stratified sample against blind expert annotation with reported inter-rater agreement. *(RQ1)*

**Objective 3 — Build a constrained causal knowledge graph**
Construct a causal knowledge graph in which candidate relationships are filtered by temporal precedence, restricted by a declared domain ontology, and weighted by statistical association with correction for multiple comparisons. *(RQ1)*

**Objective 4 — Implement multi-hop retrieval and constrained generative reasoning**
Develop a retrieval engine enumerating candidate causal paths backwards from an observed symptom, and a generative layer restricted to ranking, explanation and abstention, in which every claim cites a verifiable graph edge. *(RQ2, RQ3)*

**Objective 5 — Evaluate against baselines and isolate component contribution**
Evaluate against five comparison conditions that each remove one component, and conduct ablation studies determining whether chain depth, temporal filtering, ontological constraint and statistical weighting each contribute measurably. *(RQ2)*

**Objective 6 — Assess faithfulness, calibration and transferability**
Measure explanation grounding, confidence calibration and abstention behaviour, and evaluate transfer to unseen locations, an unseen time period, and a structurally distinct network, reporting limitations explicitly. *(RQ3, RQ4)*

---

## 5. Significance of the Study

### Methodological significance

The principal contribution is obtaining root-cause labels without manual annotation. Applied to 4,500,000 operational records, the derivation produced **310,339 labelled disruption cases**, a corpus several orders of magnitude larger than is typical for hand-annotated root cause studies. Because the derivation rule is published and the dataset is public, the benchmark is reproducible — addressing the absence of a shared evaluation basis that currently prevents comparison between methods.

### Significance for responsible AI in operations

As generative systems enter operational decision-making, verifying their outputs becomes a practical requirement rather than an academic concern. By requiring every generated claim to cite a specific graph edge, and checking those citations automatically, this research converts explanation reliability from an assumption into a measured quantity. The abstention mechanism allows the system to decline rather than guess — necessary for any system producing more diagnoses than a human team can verify.

### Practical significance for supply chain operations

Validation identified **11,303 instances** of a self-reinforcing failure in which a stockout suppresses recorded demand, causing subsequent replenishment to be under-sized, causing a further stockout. These span 9,176 store-product series across 875 stores and all 18 cities, averaging **15.29 hours** of lost availability with a mean prior-day demand deviation of z = 2.56. The pattern persists precisely because each individual figure appears reasonable in isolation.

### Empirical significance

Two findings are already established independently of any model.

**Raw operational covariates do not discriminate between causes:**

| Measured mean | Supply-side failure | Demand-driven | Unaffected day |
|---|---|---|---|
| `discount` | 0.911 | 0.911 | 0.916 |
| `activity_flag` | 0.422 | 0.426 | 0.391 |
| `precpt` | 3.06 | 3.22 | 3.20 |

Any diagnostic model consuming absolute covariate values would fail regardless of architecture. This determines the feature design and is reported as a contribution in its own right.

**A stated assumption was tested and found partly wrong.** The initial rule treated every stockout present at opening as a delivery failure. Validation showed **35.29%** of such cases are restocked later the same day — a late delivery, not a missing one. The class was split accordingly, and the correction is reported rather than concealed.

### Significance for research practice

The study provides evidence on whether learned causal structure remains valid across locations and over time. If causal relationships drift, deployed systems degrade silently and organisations receive no indication that revalidation is required. This question appears to have received limited attention in supply chain applications.

---

## 6. Novelty of the Study

### 1. Root causes derived from *when* a failure occurs

The hour a store runs out reveals why it ran out. A store that opens already empty was not restocked; one that empties during the afternoon after selling unusually fast was overwhelmed by demand. Testing across 4.5 million records confirmed the signal and refined it: of **280,921** stores opening without stock, **64.71% stay empty** (delivery failed) and **35.29% are restocked later** (delivery was late). This produces the answer key automatically, where previously a person judged each case individually.

### 2. A hidden loop that makes stores run out repeatedly

When a store runs out, the till records only customers who bought something; those who left empty-handed disappear from the data. The store appears to have sold less than it could have, orders less next time, and runs out sooner. **11,303 cases of this loop were confirmed**, averaging 15.29 hours without stock. Normally studied as a forecasting problem, it is treated here as a chain of events to be traced backwards and explained.

### 3. The AI explains but is not asked to establish causation

Causes are established by temporal precedence and statistical testing. The language model is restricted to choosing between candidate explanations, expressing them in plain business language, and declining when evidence is weak. This responds directly to published concerns that language models produce causal-sounding text without genuine causal reasoning.

### 4. Fabrication made measurable

Every statement must reference the specific graph edge it came from, and references are checked automatically against the graph. Anything invented is caught and counted. How often the system fabricates becomes a reported result rather than an assumption.

### 5. The system may decline to answer

**41,400 cases** fit no identifiable pattern. Rather than forcing labels onto them, they are retained deliberately and used to test whether the system stays silent or guesses confidently. Most systems always produce an answer; this one is evaluated on whether it knows when not to.

### 6. Testing whether learned structure survives elsewhere and later

The framework is tested on six cities excluded from construction, and on a month outside the build period. This establishes whether causal relationships hold in unfamiliar locations and whether they weaken over time — a question rarely examined in this field, with direct consequences for anyone deploying such a system.

---

## 7. Scope of the Study

### 7.1 In Scope

**Data**
- **FreshRetailNet-50K** (primary): 4,500,000 store-product-day records · 90 days (28 March – 25 June 2024) · 18 cities · 898 stores · 865 products · hourly sales and stock availability · zero nulls in date and sales fields
- **Supplier relationship network**: 17,474 edges across 6,495 firms, of which 1,154 appear as both supplier and customer and 1,117 have three-hop downstream reach. Used for structural propagation experiments in which ground truth is computed from real topology under an injected shock
- **Last-mile delivery records** (LaDe): retained as a contingent secondary demonstration, subject to schedule

**Problem definition**
- Disruption-grade stockouts, defined relative to each store-product series' own distribution — measured at **7.82%** of records (**351,739 cases**), as distinct from routine sell-out affecting 44.3%
- Causal chains of **one to six hops**, of which **48.47% require three or more** and **33.54% require four or more** (mean 2.66, maximum 6)
- **Seven root-cause classes**: replenishment failure, late replenishment, weather-driven demand surge, promotion-driven demand surge, unexplained demand surge, chronic understock, and ambiguous — the last reserved as the abstention test set

**Technical work**
- Entity-relative deviation features computed against each series' own baseline, with an explicit fit mask preventing information leakage
- Derived labels at scale (310,339 attributable cases), plus a blind-annotated gold set of 200 cases stratified by class and chain depth
- Causal graph construction under temporal, ontological and statistical constraints, stored in a graph database
- Backward multi-hop path retrieval with hop budget, beam search, cycle handling and a fan-out cap
- Generative reasoning restricted to ranking, explanation and abstention, with mandatory evidence citation
- Counterfactual path ablation as the explainability method

**Evaluation**
- **Two tasks**: root cause localisation (200 cases) and causal chain reconstruction (125 cases)
- Six comparison conditions including a majority-class floor, nine ablation studies
- Accuracy, macro-F1, per-class performance, path reconstruction, directional accuracy, grounding rate, abstention precision and recall, calibration, retrieval recall, latency and cost
- Spatial hold-out (six unseen cities), temporal hold-out (one unseen month), structural transfer to the supplier network

### 7.2 Out of Scope

**Not attempted**
- **Cross-dataset causal integration.** The three datasets share no common entity identifier, no overlapping period and no shared industry sector — the supplier network comprises steel, automotive, chemical, energy and mining firms with no food or grocery presence. No causal link between them is claimed or constructed
- Prediction or forecasting of future disruptions; the research is diagnostic
- Inventory optimisation or replenishment policy design
- **Automated corrective action generation** — excluded because no measurable evaluation criterion could be defined within the timeframe; identified as future work
- **Autonomous multi-agent architectures** — excluded on the same basis
- Model fine-tuning or training of new language models
- Production deployment, user interface development, real-time operation
- Seasonal analysis, which 90 days cannot support
- Physical infrastructure failure, port congestion, customs processes or international freight, none of which are observable in the available data

**Acknowledged boundaries**
- Findings derive from a single retailer in a single country and are not claimed to generalise to other sectors
- Supplier network propagation uses real topology with a simulated shock, labelled as such throughout
- Statistical relationships assume no unmeasured confounding, which cannot be verified from observational data
- **Chronic understock** denotes a persistent allocation state rather than a discrete triggering event. It is retained as an actionable diagnostic category but yields a one-hop attribution rather than a traceable chain, and is excluded from the chain reconstruction task
- At the evaluation scale adopted, only substantial differences between methods are statistically detectable

---

## 8. Methodology Design

Quantitative, positivist experimental design. All claims are settled by measurement against a frozen benchmark under controlled conditions.

### Stage 1 — Data preparation

Hourly sales and stock arrays are expanded into per-record features: stockout onset hour, duration, pre-onset sales rate, and mid-day restock indicator. Supplier records are assembled into a directed firm graph with cycle handling.

### Stage 2 — Baseline and deviation engine

Because absolute covariate values carry negligible discriminative signal, all features are expressed as deviation from each entity's own historical distribution, segmented by day of week.

**Leakage discipline.** Every baseline function requires an explicit fit mask; none computes statistics over its full input by default.

| Evaluation | Baselines fitted on | Graph built from |
|---|---|---|
| Main evaluation | All days except test cases | All cases except the test set |
| Temporal hold-out | **Days 1–60 only** | Days 1–60 only |
| Spatial hold-out | Each store's own history | **Cities 1–12 only** |

The spatial row reflects deployment reality: a new store accumulates its own sales baseline while inheriting causal knowledge learned elsewhere.

### Stage 3 — Symptom definition

A disruption is a stockout exceeding that store-product series' own 90th percentile with a minimum duration of three hours. This yields **351,739 cases (7.82%)**, distinguishing genuine disruption from the routine depletion affecting 44.3% of records.

### Stage 4 — Ground-truth derivation

Root causes are assigned using onset timing, restock behaviour, deviation of the pre-onset selling rate, and exogenous conditions. Cases matching no rule are retained as `AMBIGUOUS`.

Thresholds were selected by sensitivity analysis across twelve configurations against criteria declared in advance, and frozen on 25 September 2026 in `config/thresholds.yaml`: `surge_z = 1.0` (one standard deviation above the series' own mean), `chronic_freq_7d = 0.3`, `weather_z = 1.0`.

**Measured label distribution across 351,739 disruption cases:**

| Class | Count | Share | Hops |
|---|---:|---:|---:|
| REPLENISHMENT_FAILURE | 82,683 | 23.51% | 2 |
| CHRONIC_UNDERSTOCK | 71,308 | 20.27% | 1 |
| DEMAND_SURGE_PROMO | 69,613 | 19.79% | 4 |
| DEMAND_SURGE_UNEXPLAINED | 46,324 | 13.17% | 3 |
| AMBIGUOUS *(abstention set)* | 41,400 | 11.77% | — |
| DEMAND_SURGE_WEATHER | 23,183 | 6.59% | 4 |
| LATE_REPLENISHMENT | 17,228 | 4.90% | 2 |

**Attributable cases: 310,339.** Majority class in the natural distribution: 26.64%.

### Stage 5 — Causal chain construction

Each labelled case expands into an ordered chain from trigger to symptom. The deepest verified chain spans six hops:

```
precipitation anomaly → demand rate surge → early depletion
  → extended stockout → censored demand → understated replenishment
    → repeat stockout
```

confirmed in **11,303 instances**.

**Measured depth distribution across 310,339 attributable cases:**

| Band | Cases | Share |
|---|---:|---:|
| ≤2 hops | 159,916 | 51.53% |
| 3 hops | 46,324 | 14.93% |
| ≥4 hops | 104,099 | 33.54% |

Mean 2.66 hops; maximum 6. Because depth varies substantially, evaluation is split into two tasks (§9.2) and every metric is additionally reported stratified by depth band.

### Stage 6 — Causal graph construction

Candidate edges pass three filters in sequence:

1. **Temporal precedence** — the cause must precede the effect, resolved to the hour
2. **Ontological admissibility** — edges restricted to types declared in a published domain specification
3. **Statistical weighting** — conditional lift stratified by city, day of week and product category, with Granger testing where series permit and Benjamini–Hochberg correction across all tests

Edges carry weight, confidence interval, adjusted p-value, supporting observation count, and provenance.

### Stage 7 — Retrieval and generative reasoning

Retrieval traverses backwards from the symptom, enumerating admissible paths within a hop budget using beam search with cycle protection. Expansion from any single node is capped at its 50 highest-weighted incoming edges, because city-level context nodes connect to thousands of store-level nodes. Retrieval recall is measured independently, with and without the cap, before any generative component is introduced.

The language model then ranks candidates, produces a business-language explanation with mandatory edge citations, and returns an abstention verdict where no path clears threshold.

### Stage 8 — Validation

A stratified sample of **200 cases** is independently annotated by two blind annotators who see raw evidence only — never model output, never the derived label. The second annotator is the project supervisor, which normally removes the human-subjects review requirement; this is confirmed in writing with the institution in Week 0.

A **10-case pilot** precedes full annotation. Agreement is reported as Cohen's κ, with third-party adjudication of disagreements. Agreement between derived and expert labels is reported as a result in its own right and is **never used to adjust the derivation rule**.

At least **40 gold cases are drawn from the held-out final month**, so label accuracy can be compared across periods.

---

## 9. Experimental Design

### 9.1 Design type

Within-subjects controlled comparison. Every method is evaluated on an identical frozen test set, permitting paired statistical testing and ensuring differences cannot be attributed to sample variation.

### 9.2 Two evaluation tasks

Chain depth varies across the corpus, so a single aggregate figure would overstate multi-hop performance.

| | **Task A — Root Cause Localisation** | **Task B — Chain Reconstruction** |
|---|---|---|
| Corpus (gold) | **200 cases** | **125 cases** |
| Corpus (full) | 310,339 | 150,423 |
| Question | Does it name the right cause? | Does it recover the full path? |
| **Majority floor (gold)** | **21.50%** | **28.00%** |
| Majority floor (natural) | 26.64% | 46.28% |
| Metrics | acc@1, acc@3, macro-F1, per-class | path P/R/F1/F2, exact match, direction, hop completeness |

The multi-hop claim belongs to Task B. Task A is a classification problem and is labelled as such.

### 9.3 Gold set composition

Stratified by class **and** depth, so Task B remains viable:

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

**Budget:** 53 annotation hours · 2,400 LLM calls · ≈7.2M tokens.

Only the *evaluation* is constrained by annotation effort. The causal graph is built from all 310,339 labelled cases at zero annotation and zero LLM cost. A small evaluation set does not imply a small study.

### 9.4 Comparison conditions

| ID | Method | Graph | LLM | Component isolated |
|---|---|---|---|---|
| **EXP-00** | **Majority class** | ✗ | ✗ | **The floor — 21.50% (A) / 28.00% (B)** |
| EXP-01 | Unstructured LLM | ✗ | ✓ | Value of structure |
| EXP-02 | Similarity-based retrieval | ✗ | ✓ | Structure versus similarity |
| EXP-03 | Statistical association only | ✓ | ✗ | Value of generative reasoning |
| **EXP-04** | **Rule-recovery diagnostic** | ✓ | ✗ | **Benchmark property, NOT a baseline** |
| ABL-10 | Graph traversal only | ✓ | ✗ | Reasoning versus mechanical selection |
| **EXP-05** | **Proposed framework** | ✓ | ✓ | **Complete system** |

### 9.5 Transfer conditions

| ID | Condition | Question addressed |
|---|---|---|
| EXP-06 | Six unseen cities | Does causal structure transfer across locations? |
| EXP-07 | Unseen final month | Does causal structure remain stable over time? |
| EXP-08 | Supplier network propagation | Does the framework operate on a structurally different network? |

### 9.6 Ablation studies

Hop budget at one, two, three and five; temporal filter disabled; ontological constraint disabled; statistical weighting disabled; abstention disabled; reduced-capacity local model; beam width variation.

**The single-hop ablation is decisive.** A single-hop system should perform comparably on Task A and poorly on Task B. If it performs well on Task B, the central premise requires revision — and that must be reported.

### 9.7 The near-tie subset

A case is a **near-tie** when the top two candidate paths differ in aggregate weight by **less than 0.10**. Accuracy on this subset is reported separately for every method.

This exists because EXP-05 risks merely reproducing EXP-04: a language model that selects the highest-weighted path is doing what traversal already does. If EXP-05 exceeds EXP-04 on near-ties but not overall, the finding is precise — generative reasoning contributes discrimination where statistical evidence is ambiguous, rather than raw accuracy throughout.

### 9.8 Controlled variables

Test set, random seed, temperature, model version, prompt template, decision thresholds, ontology, near-tie threshold and fan-out cap are all fixed before experimentation and remain unchanged. Adjustment after observing results would invalidate every subsequent measurement.

### 9.9 Measured variables

Localisation accuracy at rank one and three; path precision, recall, F1 and F2; exact chain match; directional accuracy; hop completeness; macro-F1 and per-class performance; grounding rate; abstention precision and recall; calibration error; retrieval recall with and without fan-out cap; near-tie accuracy; expert plausibility rating; latency, token consumption and cost.

### 9.10 Statistical analysis

Paired comparison throughout. McNemar's test for binary outcomes between two methods; Cochran's Q across all conditions; Wilcoxon signed-rank for continuous per-case measures; Friedman with Nemenyi post-hoc for multiple comparison; bootstrap percentile confidence intervals; Holm–Bonferroni correction across baseline comparisons. All generative conditions run at three seeds with variance reported.

**Power, stated honestly:**

| Comparison | n | Detectable effect (80% power) |
|---|---:|---|
| Task A | 200 | d ≈ 0.28 |
| Task B | 125 | d ≈ 0.36 |

EXP-05 versus the naive baselines should be clearly measurable. **EXP-05 versus EXP-04 will only reach significance if the difference is substantial.** This is stated in the thesis rather than discovered at viva.

**Optional expansion.** A held-out set of 2,000 cases in the natural distribution may be added for the headline comparison alone, raising detectable effect to d ≈ 0.09. This is an enhancement, not a requirement; the 200-case design constitutes a complete thesis.

**Interpretation constraint.** A performance drop under temporal hold-out may be attributed to causal drift **only if** label accuracy is shown to be stable across periods. If label accuracy also declines, the result is reported as confounded and no drift claim is made.

---

## 10. Expected Outcomes

### Primary deliverables

- A **reproducible labelled benchmark** of 310,339 retail disruption cases with derived root causes — of which 150,423 carry chains of three or more hops — accompanied by a blind-annotated validation set of 200 cases with reported inter-annotator agreement
- A **working diagnostic framework** that accepts an observed stockout and returns a traced causal chain, a business-language explanation with cited evidence, and a confidence assessment or abstention
- A **causal knowledge graph** of retail disruption relationships with statistically weighted, significance-tested edges and a published ontology
- A **complete pre-registration record** documenting every design decision and its evidence before experimentation

### Expected empirical findings

- **Quantified comparison** across six conditions, establishing whether structured causal reasoning outperforms unstructured generative reasoning, similarity retrieval, statistical association and graph traversal alone
- **A measured fabrication rate** — the proportion of generated claims citing evidence that does not exist — for which no comparable figure currently appears in supply chain applications
- **Evidence on abstention behaviour**: whether the system correctly withholds judgement on the 41,400 unattributable cases, or produces confident but unsupported diagnoses
- **Calibration evidence** on whether stated confidence corresponds to observed accuracy
- **Determination of necessary chain depth.** Because 51.53% of cases have chains of two hops or fewer while 33.54% require four or more, results are reported stratified by depth band rather than aggregated
- **Near-tie evidence** on whether generative reasoning adds discrimination where statistical evidence is ambiguous
- **Transfer evidence** across six unseen cities and one unseen month, indicating whether learned causal structure is location-specific or time-limited

### Findings already established

| Finding | Evidence |
|---|---|
| Stockout onset timing is bimodal and causally informative | 7.8% of events present at opening; separate concentration of 28.5% at 16:00–18:00 |
| Opening stockouts divide into two distinct failures | Of 280,921 such cases, 64.71% stay empty (delivery failed), 35.29% are restocked later (delivery late) |
| Raw covariates do not discriminate between causes | Discount means 0.911 / 0.911 / 0.916 across supply failures, demand-driven stockouts, unaffected days |
| The censored-demand feedback loop is real and common | 11,303 cases across 9,176 series, 875 stores, all 18 cities, mean 15.29 hours |
| Disruption-grade stockouts are distinguishable from routine sell-out | 7.82% (351,739) against 44.3% experiencing some stockout |
| Chain depth varies substantially | Mean 2.66 hops; 48.47% require three or more; maximum 6 |

### Anticipated contributions to practice

- A method by which retailers can distinguish failed from late deliveries, and both from demand surges, automatically and without manual case review
- Identification of a recurring, self-reinforcing loss pattern not visible in conventional reporting
- Evidence on the reliability of generative explanations in operational settings
- An indication of whether such systems require periodic revalidation

### Outcomes reportable irrespective of direction

The design yields a defensible result under every outcome.

- Should the generative component fail to improve on graph traversal, the finding that structured retrieval accounts for diagnostic performance while generative reasoning contributes explanation quality is itself informative
- Should single-hop reasoning match multi-hop, that constitutes evidence about the nature of the problem
- Should fabrication prove frequent, that is a safety finding of direct practical relevance
- Should transfer fail, that is a deployment-relevant warning

Each is reported with supporting measurement rather than concealed. This commitment is recorded before experimentation precisely so that it cannot be revisited afterwards.

---

## 11. Pre-Registration Record

All design parameters were fixed before any model was executed. Full rationale in `docs/DECISION_LOG.md`.

| ID | Decision | Value |
|---|---|---|
| D-001 | Attribution thresholds | `surge_z 1.0` · `chronic_freq_7d 0.3` · `weather_z 1.0` |
| D-002 | Opening-stockout class split | `REPLENISHMENT_FAILURE` / `LATE_REPLENISHMENT` |
| D-003 | Two evaluation tasks | Task A 310,339 · Task B 150,423 |
| D-004 | Gold and silver roles | *Superseded by D-007* |
| D-005 | Leakage discipline | `fit_mask` mandatory; no full-input defaults |
| D-006 | Near-tie threshold | Weight gap < 0.10 |
| D-007 | Evaluation scale | 200 gold cases, class + depth stratified |
| D-008 | Chronic understock | Reframed as operational state; excluded from Task B |
| D-009 | Annotator 2 | Project supervisor; 10-case pilot in Week 3 |
| D-010 | Drift versus label noise | ≥40 gold cases from the held-out month |
| D-011 | Retrieval fan-out cap | 50 edges per node |

**These values are frozen.** Any change requires a new decision entry, a new experiment identifier, and disclosure in the thesis.

---

## Summary Position

The research addresses a diagnostic gap in supply chain analytics, where existing systems report symptoms while the actionable cause lies several steps upstream.

Its principal contribution is a method for deriving root-cause labels from operational data at scale — producing 310,339 labelled cases from a public dataset, where comparable studies rely on a few hundred hand-annotated examples or proprietary data. Upon this it constructs a framework in which generative AI explains rather than infers, cites evidence that can be mechanically verified, and declines where evidence is insufficient.

Evaluation covers two tasks with measured floors of 21.50% and 28.00%, six comparison conditions, nine ablations, and three transfer settings — with every design parameter frozen in advance and every outcome, including null and negative results, committed to publication before the first experiment is run.
