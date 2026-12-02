# Research Novelty Analysis

## GenAI-Based Multi-Hop Root Cause Analysis for Supply Chain Disruptions

**Prepared:** 25 September 2026
**Status of the research:** design and data-profiling complete; experiments not yet run
**Audience:** supervisor, examiners, and the candidate for viva preparation

---

## ⚠️ Important Qualification Before Reading

This analysis is written **before the experiments have been carried out**. That affects what can honestly be claimed.

| Category | Status |
|---|---|
| Dataset properties | ✅ **Measured** — real numbers from the actual files |
| Ground-truth mechanism | ✅ **Measured** — the signal exists and has been verified |
| Empirical finding on covariates | ✅ **Measured** — already a genuine result |
| Model accuracy, faithfulness, abstention quality | ⏳ **Not yet known** — cannot be claimed |
| Performance vs baselines | ⏳ **Not yet known** — cannot be claimed |

Accordingly, **Section 6.7 (Performance-Based Contribution) is deliberately left empty**, and every forward-looking claim is marked as *projected* rather than demonstrated.

---

## 1. Research Topic Understanding

**Title:** GenAI-Based Multi-Hop Root Cause Analysis for Supply Chain Disruptions

**Domain:** Supply chain analytics, causal reasoning, applied generative AI

**What the research is trying to do, in one sentence:**

When something goes wrong in a supply chain — a shop runs out of stock, a delivery arrives late — existing systems report *that* it happened. This research builds a system that traces *why* it happened, following a chain of connected causes backwards from the symptom to the original trigger, and then explains that chain in ordinary business language.

**The core technical shape:**

```
Observed symptom  →  search backwards through a causal graph
                  →  find candidate explanation chains
                  →  AI ranks, explains, or declines to answer
```

**What makes it "multi-hop":** the system does not stop at the immediate cause. It keeps going back. A stockout might be caused by a demand surge, which was caused by rain, which happened on a day when yesterday's replenishment was already too small — and that under-ordering was itself caused by a previous stockout hiding true demand.

---

## 2. Research Problem

**The practical problem.** Supply chain teams are given symptoms, not diagnoses. A report saying *"Store 412 ran out of tomatoes"* does not say whether to phone the supplier, adjust the order quantity, or investigate a forecasting error. Each of those is a different action, and choosing wrongly wastes time while the problem repeats.

**Why the cause is hard to find.** The real cause is often several steps removed from the visible symptom, and the steps in between can look individually unremarkable. Nobody notices a chain of four ordinary-looking events.

**Why existing AI has not solved it.** Most supply chain AI is built to *predict* (what will sales be?) or to *optimise* (how much should we order?). Comparatively little is built to *diagnose* (why did this go wrong?). Prediction and diagnosis are different problems: a model can forecast a stockout accurately without having any idea what causes one.

**The specific research problem.** Can a system combining a causal knowledge graph with a large language model reconstruct multi-step causal chains from operational supply chain data, explain them reliably, and know when it does not have enough evidence to answer?

---

## 3. Existing Research Gap

Four gaps are identified. Each follows the requested structure.

### Gap 1 — There is no shared answer key for this problem

**What existing research does:** Studies that attempt root cause analysis in supply chains typically either hand-label a small number of cases, work with proprietary company data that cannot be shared, or generate synthetic scenarios.

**What is missing:** A publicly reproducible set of cases where the true root cause is known, allowing different methods to be compared on equal terms.

**Why the limitation matters:** Without a shared answer key, every paper reports results on its own private setup. Nobody can tell whether method A is genuinely better than method B, or merely evaluated on easier cases. The field cannot accumulate evidence.

**How this research addresses it:** It derives root-cause labels arithmetically from the timing pattern already recorded in a public dataset, producing thousands of labelled cases without manual annotation, and validates a sample of them against independent human judgement.

**Evidence from this research:** Profiling of 400,000 rows found 181,435 stockout events whose onset hour separates into two distinct modes — 7.8% at store opening and a 28.5% concentration in the 16:00–18:00 window — corresponding to supply-side and demand-side failure respectively.

*Verification required: a systematic search must confirm that no comparable public benchmark already exists (see Section 14).*

---

### Gap 2 — Diagnosis is treated as a single step, not a chain

**What existing research does:** Where causes are identified at all, systems typically identify one cause for one symptom — a classification problem.

**What is missing:** Treatment of causation as a *sequence*, where the actionable cause may be several steps removed from the symptom.

**Why the limitation matters:** Single-step diagnosis identifies the last thing that happened, not the thing worth fixing. Being told "the shelf was empty because stock ran out" is true and useless.

**How this research addresses it:** It constructs and evaluates explicit multi-step chains, and tests directly (through an ablation) whether the additional steps actually improve diagnosis or merely add complexity.

**Evidence:** A six-step chain has been identified in the dataset structure, linking weather, demand, depletion, stockout, suppressed sales records, and subsequent under-ordering.

---

### Gap 3 — Nobody measures whether the AI's explanation is real

**What existing research does:** Papers applying language models to supply chain problems generally report accuracy, and sometimes report qualitative examples of the model's output.

**What is missing:** Measurement of whether the explanation is grounded in actual evidence, or invented by the model.

**Why the limitation matters:** Language models produce fluent, confident text regardless of whether they have evidence. An explanation that sounds authoritative but was fabricated is worse than no explanation, because it is actionable and wrong.

**How this research addresses it:** Every claim the model makes must carry the identifier of the specific graph edge supporting it. Identifiers are then automatically checked against the graph, making fabrication mechanically detectable and countable.

**Evidence:** Structured output schema with mandatory `evidence_refs`, plus an automated grounding check comparing cited identifiers against the graph.

*This mechanism is designed and specified. Its results are not yet known.*

---

### Gap 4 — Nobody asks whether learned causal structure stays valid

**What existing research does:** Models are trained on a dataset, evaluated on a held-out portion of the same dataset, and reported.

**What is missing:** Testing whether relationships learned in one location or time period still hold in a different location or a later period.

**Why the limitation matters:** If causal relationships drift, any deployed system would silently degrade. Organisations would not know they needed to retrain.

**How this research addresses it:** Two hold-out designs — building the causal graph on 12 cities and testing on 6 unseen ones, and building on the first 60 days and testing on the final 30.

**Evidence:** The dataset contains 18 cities and 90 days, which is sufficient for both designs.

---

## 4. What Existing Approaches Generally Do

Based on the literature reviewed in the proposal:

| Approach | What it does well | What it does not do |
|---|---|---|
| Forecasting and demand prediction | Estimates future values accurately | Says nothing about causes |
| Inventory optimisation | Recommends order quantities | Assumes the cause is already understood |
| Knowledge graphs for supplier visibility | Maps relationships between firms; predicts hidden links | Stops at relationship discovery; does not trace failures |
| Enterprise reasoning systems | Diagnoses blockages within one organisation's workflows | Confined to internal processes |
| Causal knowledge graphs in specific industries | Genuine cause-and-effect reasoning | Built for one narrow domain |
| Root cause analysis in IT systems | Mature multi-step diagnosis | Built for software telemetry, not physical goods |
| Resilience simulation | Models how disruptions spread and recover | Optimises response rather than diagnosing origin |

**The overall pattern:** the field has reasoning capability, structural capability, and diagnostic intent — but these tend to appear separately, and the diagnostic work is generally confined to a single organisation or a single industry.

> **Important caution on how this gap is phrased.** The submitted proposal states that *no* prior work traces disruptions across multiple hops. That claim is too strong and is contradicted by two entries in the proposal's own comparison table. The defensible version is narrower: existing multi-hop causal work is confined to single organisations or single industries, offers no shared benchmark, and does not report explanation faithfulness.

---

## 5. Proposed Research Approach

```
Raw operational data
      ↓
Establish what is NORMAL for each store/product individually
      ↓
Identify genuine disruptions (not routine sell-outs)
      ↓
Derive the root cause from the TIMING of the failure
      ↓
Expand each case into a full causal chain
      ↓
Build a causal graph, filtered by time order, domain logic, and statistical testing
      ↓
Search the graph backwards from symptom to root cause
      ↓
AI ranks candidates, explains in business language, or declines
      ↓
Compare against four baselines; test on unseen cities and unseen time
```

**The deliberate design decision:** the AI is *not* asked to discover causality. Causal structure comes from time-ordering and statistical testing. The language model's role is to rank, explain, and abstain. This is a direct response to published criticism that language models do not genuinely perform causal reasoning — the architecture assumes that criticism is correct rather than ignoring it.

---

## 6. Detailed Novelty Analysis

### 6.1 Problem-Level Novelty

**Assessment: Moderate**

The research reframes an existing problem rather than discovering a new one. Stockouts are heavily studied — but they are studied as something to *predict*. Treating a stockout as something to *diagnose backwards through a chain* is a meaningful reframing.

The more specific reframing is stronger: taking the "censored demand" phenomenon — where a stockout suppresses recorded sales, which then distorts future ordering — and treating it as a **root-cause tracing problem** rather than a forecasting correction problem. This connects two previously separate literatures (demand censoring, and root cause analysis).

**What is new:** the framing of a known operational phenomenon as a multi-step diagnostic target.

---

### 6.2 Methodological Novelty

**Assessment: Moderate**

The individual components are established: knowledge graphs, statistical association testing, graph traversal, retrieval-augmented generation. None is invented here.

What differs is **the ordering and the division of labour**:

| Typical approach | This research |
|---|---|
| LLM interprets data and infers causes | Statistics and time-ordering establish structure; LLM only ranks and explains |
| Explanation produced freely as text | Explanation must cite specific graph edges, enabling automatic verification |
| System always returns an answer | System may decline when evidence is insufficient |

> **Honest caveat.** A methodology is not novel simply because it chains several existing techniques together. The defensible claim here is narrower: the *constraint structure* is unusual — the language model is deliberately prevented from performing causal inference, and its output is made mechanically checkable. This is a design contribution, not a new algorithm.

---

### 6.3 Integration / Combination Novelty

**Assessment: Moderate — meaningful integration rather than simple combination**

Applying the distinction the framework requires:

**Simple combination would be:** "we used a knowledge graph and we used an LLM." That alone is not novel.

**Meaningful integration is present because** the components solve each other's specific weaknesses:

- The graph cannot explain itself to a human → the LLM provides this
- The LLM invents plausible causes → the graph constrains it to verified edges
- The LLM's citations can be checked against the graph → fabrication becomes measurable
- The graph's edge weights supply a threshold → this is what makes abstention possible

Each component addresses a named limitation of the other. That meets the stated bar for integration novelty.

---

### 6.4 Dataset / Data Novelty

**Assessment: Strong — but for the *annotation strategy*, not the dataset**

FreshRetailNet-50K is publicly available. **Using a public dataset is not novelty**, and no such claim is made.

The novelty is in **how labels are created from it**.

Root-cause labels do not exist in the dataset. This research derives them from a structural property nobody has exploited for this purpose: **the hour at which a stockout begins.**

| Onset | Share (measured) | Causal reading |
|---|---|---|
| 06:00, store opening | **7.8%** | Opened empty → supply-side failure |
| 10:00–15:00 | 38.7% | Progressive depletion |
| 16:00–18:00 | **28.5%** | Evening demand peak → demand-side failure |

This is a **new annotation strategy applied to an existing dataset** — explicitly listed as a valid form of data novelty. It converts a problem that would require thousands of hours of expert labelling into an automated derivation.

**Supporting empirical finding, already measured:** raw business covariates cannot separate the causes.

| Measured mean | Supply failure | Demand-driven | Normal day |
|---|---|---|---|
| discount | 0.911 | 0.911 | 0.916 |
| promotion flag | 0.422 | 0.426 | 0.391 |
| rainfall | 3.06 | 3.22 | 3.20 |

These values are effectively identical, which means any model using raw covariates would fail. This determines the entire feature design and is itself a reportable finding.

---

### 6.5 Application / Domain Novelty

**Assessment: Application-level contribution only**

Multi-hop reasoning over graphs exists in other fields — notably IT incident diagnosis, where it is mature. Applying it to fresh-grocery retail replenishment is a new application context, but **this should not be presented as methodological novelty.**

The honest framing: *"this research applies multi-hop causal reasoning, established in IT incident analysis, to physical retail replenishment, where the data structures and failure modes differ substantially."*

---

### 6.6 Evaluation Novelty

**Assessment: Strong**

This is where the research contributes most beyond the norm for this domain.

| Evaluation dimension | Usual practice in this literature | This research |
|---|---|---|
| Accuracy | ✅ Reported | ✅ Reported, plus per-class and macro-F1 |
| Naive floor comparison | Often absent | ✅ Majority-class baseline included |
| Component isolation | Rare | ✅ Four baselines, each removing one component |
| Chain depth necessity | Rarely questioned | ✅ Ablation testing whether multi-hop is needed at all |
| Explanation faithfulness | Rarely measured | ✅ Hallucinated-edge rate |
| Abstention | Almost never | ✅ Precision and recall of "insufficient evidence" |
| Confidence reliability | Rare | ✅ Calibration error |
| Unseen locations | Rare | ✅ Spatial hold-out |
| Unseen time periods | **Very rare** | ✅ Temporal hold-out |
| Human validation | Sometimes | ✅ Blind annotation with agreement statistics |

The **temporal hold-out** is the most distinctive element. It asks whether learned causal structure remains valid as conditions change — a question this domain's literature appears not to ask.

Notably, the evaluation is designed so that **a negative result is still reportable.** If the AI component adds nothing beyond graph traversal, the design detects and reports that.

---

### 6.7 Performance-Based Contribution

**Cannot be assessed. No experiments have been run.**

No claim of performance improvement is made or should be made at this stage. When results exist, each comparison must be reported in the form:

> *Baseline method → Proposed method → Metric → Result → Difference, with confidence interval*

and must be distinguished as methodological, empirical, or merely a better score on one dataset.

---

### 6.8 Practical Novelty

**Assessment: Moderate**

| Current Problem | Proposed Improvement | Practical Benefit |
|---|---|---|
| Reports say *what* failed, not *why* | Traced causal chain with explanation | Planner knows which action to take |
| Analysts manually investigate case by case | Automated tracing across thousands of cases | Investigation time reduced |
| Hidden feedback loops persist unnoticed | Chains spanning multiple days are surfaced | A self-reinforcing problem becomes visible |
| AI explanations cannot be trusted or checked | Every claim cites verifiable evidence | Explanation can be audited |
| Systems answer even when uncertain | System can decline | Human attention directed where it is needed |

---

### 6.9 Theoretical / Conceptual Novelty

**No strong theoretical novelty was identified from the available information.**

The research does not propose a new theory of supply chain causation, a new mathematical framework, or a new causal inference method. It applies established statistical and graph techniques within a new evaluation structure.

There is a minor **conceptual contribution**: a classification scheme for stockout root causes grounded in failure timing (replenishment failure, weather-driven surge, promotion-driven surge, unexplained surge, chronic understock, ambiguous). This is a useful taxonomy but does not constitute theoretical novelty, and should not be presented as such.

---

### 6.10 Empirical Novelty

**Assessment: Strong — and partly already demonstrated**

Two empirical findings already exist from data profiling, independent of any model:

**Finding 1 — Stockout onset time is bimodal and causally meaningful.** Measured across 181,435 stockout events: a spike at opening hour and a separate concentration in the evening window, corresponding to structurally different failure types.

**Finding 2 — Raw operational covariates do not discriminate between causes.** Measured means for discount, promotion and rainfall are near-identical across supply failures, demand-driven stockouts and clean days. This is a genuine negative empirical result with direct methodological consequences.

Findings projected but not yet obtained: hallucination rate, abstention quality, calibration, spatial and temporal transfer, and whether multi-hop outperforms single-hop.

---

## 7. Strongest Novelty Points

Five points survive scrutiny. Presented in the required structure.

---

### Core Novelty 1 — Root-cause labels derived from failure timing

**Simple explanation:**
If a shop is out of bread at 7am when it opens, nobody bought it — the delivery failed. If it's out of bread at 4pm, customers bought it all. The same empty shelf, two opposite causes, and the only thing distinguishing them is *what time* it was empty. This research uses that insight to work out the cause of stockouts automatically, for millions of records, instead of having a person judge them one at a time.

**Research contribution:**
An automated method for producing root-cause labels at scale from a public dataset, enabling a benchmark to be constructed where none currently exists.

**Difference from existing work:**
Existing root-cause studies in this domain rely on manual labelling, proprietary data, or synthetic scenarios. This derives labels from a structural property of the data itself.

**Why it matters:**
It removes the bottleneck that has prevented benchmark construction in this area. Manual annotation of a comparable corpus would require thousands of hours.

**Evidence:**
Measured onset-hour distribution across 181,435 stockout events: 7.8% at opening, 28.5% concentrated at 16:00–18:00, showing clear bimodality.

**Novelty type:** Data / Annotation strategy
**Claim strength:** **Strong**
**Confidence:** **Medium-High** — the signal is measured and real; the claim that no equivalent benchmark exists requires literature verification.
**To verify:** systematic search for existing public multi-hop supply chain RCA benchmarks.

---

### Core Novelty 2 — Treating the censored-demand loop as a diagnostic chain

**Simple explanation:**
A restaurant makes 30 portions. Fifty people want them; twenty leave disappointed. The till records 30 sold, because it cannot count people who walked away. Next week they make 30 again — and run out sooner. The records under-count real demand every time they run out, so the problem quietly worsens. This research asks a system to detect that loop and trace it backwards.

**Research contribution:**
Reframes a known operational phenomenon as a multi-step root-cause tracing target, connecting two previously separate research areas.

**Difference from existing work:**
Censored demand is studied as a *forecasting correction* problem — how to estimate true demand from truncated observations. Treating it as a *chain to be traced and explained* appears not to have been done.

**Why it matters:**
This kind of self-reinforcing loop is costly precisely because every individual number looks reasonable. It is only visible when the full chain is followed.

**Evidence:**
A six-step chain is identifiable in the dataset structure: weather → demand surge → early depletion → extended stockout → suppressed sales record → under-ordering → repeat stockout. The dataset was published specifically to study demand censoring, confirming the phenomenon is real in this data.

**Novelty type:** Problem-level / Integration
**Claim strength:** **Strong**
**Confidence:** **Medium** — the mechanism is documented; the *framing* as an RCA target needs literature verification.
**To verify:** search whether censored demand has been treated as a causal-tracing problem elsewhere. Also: **count how many such cases actually exist in the data before building the thesis around it.**

---

### Core Novelty 3 — Testing whether causal structure stays valid over time

**Simple explanation:**
A shop manager with ten years of experience in one city gets transferred to another. Do their instincts still work? And do they still work six months later when the season changes? AI systems have the same problem — they learn patterns from what they saw, and nobody usually checks whether those patterns survive a change of place or time.

**Research contribution:**
Two hold-out designs — unseen cities and an unseen later time period — testing whether learned causal structure transfers.

**Difference from existing work:**
Standard practice evaluates on a random hold-out from the same period and same locations, which does not test transfer at all.

**Why it matters:**
If causal structure drifts, deployed systems degrade silently. Whether this happens is a practically important and apparently unexamined question in this domain.

**Evidence:**
Dataset contains 18 cities and 90 days, sufficient for both designs. Implementation cost is approximately one day each.

**Novelty type:** Evaluation
**Claim strength:** **Moderate-Strong**
**Confidence:** **Medium** — hold-out testing is standard elsewhere; its novelty here rests on absence from this specific literature.
**To verify:** search for temporal-transfer evaluation in supply chain causal or knowledge-graph research.

---

### Core Novelty 4 — Making AI fabrication measurable

**Simple explanation:**
Ask a new employee why the delivery was late. They don't know, so they invent something plausible about roadworks. It sounds convincing. Now change the rule: every claim must come with the reference number of the record it came from — and the reference numbers get checked. Inventing becomes very hard.

**Research contribution:**
An evaluation mechanism in which every generated claim must cite a specific graph edge, allowing fabricated evidence to be detected and counted automatically.

**Difference from existing work:**
Supply chain GenAI studies typically report accuracy and illustrative examples. Systematic measurement of whether explanations are grounded appears uncommon.

**Why it matters:**
A system that is accurate but fabricates evidence when wrong is more dangerous than a less accurate one that never fabricates, because the failure mode is invisible to the user.

**Evidence:**
Structured output schema with mandatory evidence identifiers; automated verification against the graph.

**Novelty type:** Evaluation
**Claim strength:** **Moderate**
**Confidence:** **Medium** — the technique exists in RAG research generally; novelty is in applying and reporting it in this domain.
**To verify:** whether faithfulness metrics have been reported in supply chain LLM applications.

---

### Core Novelty 5 — Allowing the system to decline

**Simple explanation:**
A doctor who always gives a diagnosis, even with no evidence, is more dangerous than one who sometimes says "I'd rather run a test." Most AI systems are the first kind. This one can say it does not have enough evidence.

**Research contribution:**
An explicit abstention mechanism, evaluated with precision and recall against cases that genuinely cannot be attributed.

**Difference from existing work:**
Most systems always produce an answer, so the question of appropriate silence is not evaluated.

**Why it matters:**
In deployment, a system producing hundreds of diagnoses weekly cannot have all of them checked. Flagging uncertain cases directs limited human attention.

**Evidence:**
The labelling process produces a natural `AMBIGUOUS` class — cases no rule can attribute — providing a ready-made test set.

**Novelty type:** Evaluation / Practical
**Claim strength:** **Moderate**
**Confidence:** **Medium**
**To verify:** whether abstention is reported in comparable supply chain diagnostic systems.

---

## 8. Before vs After Comparison

### Contribution 1 — Ground truth

| | |
|---|---|
| **Before** | Root causes hand-labelled, taken from proprietary data, or simulated |
| **Limitation** | Small corpora, unshareable, no comparability between studies |
| **Proposed change** | Derive labels from stockout onset timing |
| **After** | Thousands of labelled cases from public data, reproducible by others |
| **Contribution** | Removes the annotation bottleneck blocking benchmark creation |

### Contribution 2 — Chain depth

| | |
|---|---|
| **Before** | One symptom, one cause |
| **Limitation** | Identifies the last event, not the actionable one |
| **Proposed change** | Trace chains of up to six steps, and test whether depth helps |
| **After** | Multi-day feedback loops become visible |
| **Contribution** | Diagnosis reaches the point where intervention is possible |

### Contribution 3 — Trust in explanations

| | |
|---|---|
| **Before** | AI explanations read as fluent prose, accepted or rejected on impression |
| **Limitation** | Fabricated explanations indistinguishable from grounded ones |
| **Proposed change** | Mandatory evidence citation, automatically verified |
| **After** | Fabrication rate becomes a reported number |
| **Contribution** | Explanation reliability becomes measurable rather than assumed |

### Contribution 4 — Validity over time and place

| | |
|---|---|
| **Before** | Evaluation on random hold-out from same period and locations |
| **Limitation** | Transfer never tested |
| **Proposed change** | Hold out entire cities and an entire later month |
| **After** | Evidence on whether causal structure drifts |
| **Contribution** | Informs whether deployed systems need periodic retraining |

---

## 9. Novelty Summary Table

| No. | Novelty Point | Type | What is New? | Evidence | Strength | Confidence |
|---|---|---|---|---|---|---|
| 1 | Labels from failure timing | Data / Annotation | Root causes derived automatically instead of hand-labelled | Measured bimodal onset: 7.8% at opening, 28.5% at 16–18 | **Strong** | Medium-High |
| 2 | Censored-demand loop as diagnostic target | Problem / Integration | A forecasting phenomenon reframed as a tracing problem | Six-step chain present in dataset structure | **Strong** | Medium |
| 3 | Evaluation breadth incl. temporal transfer | Evaluation | Tests on unseen cities and unseen months | 18 cities, 90 days available | **Strong** | Medium |
| 4 | Fabrication made measurable | Evaluation | Every claim cites a checkable edge | Structured output + automated check | Moderate | Medium |
| 5 | System may decline to answer | Evaluation / Practical | Abstention evaluated, not just accuracy | Natural AMBIGUOUS class exists | Moderate | Medium |
| 6 | Covariates do not discriminate | Empirical | Measured negative finding shaping the method | 0.911 / 0.911 / 0.916 discount across groups | Moderate | **High** |
| 7 | Constrained LLM role | Method | Model ranks and explains; does not infer causation | Architecture specification | Moderate | Medium |
| 8 | Applying multi-hop RCA to grocery replenishment | Application | New application context | Dataset and design | Supporting | High |

---

## 10. Non-Technical Explanation

Think of a shop that keeps running out of tomatoes.

Right now, the computer tells the manager *"you ran out of tomatoes."* That is all. It does not say whether to shout at the supplier, order more next time, or look into why the ordering system got it wrong — and those are completely different responses.

This research builds something that answers the *why*, by following a trail of connected events backwards.

**Five things about it are worth noting:**

**First** — it discovered that *the time of day* a shop runs out tells you the reason. Empty at 7am when the doors open means nobody delivered. Empty at 4pm means customers bought it all. That simple observation means the correct answer can be worked out automatically for millions of records, instead of a person judging them one at a time. That is what makes a proper test set possible.

**Second** — it can spot a trap that quietly damages businesses. When a shop runs out, the till only counts people who actually bought something. The customers who walked away disappointed vanish from the records. So the shop orders less next time, runs out sooner, and the problem feeds itself. Every number on the screen looks fine throughout. The system follows that trail back across days.

**Third** — it checks whether the AI is making things up. AI systems produce confident, plausible explanations whether or not they have evidence. This one has to attach a reference to every claim, and every reference is checked automatically. How often it invents things becomes a reported number rather than a hope.

**Fourth** — it is allowed to say "I don't know." Most systems always answer. A system that flags its uncertain cases lets people spend attention where it matters.

**Fifth** — it is tested in cities and months it has never seen, to find out whether what it learned actually travels.

---

## 11. Thesis-Ready Novelty Statement

> This research contributes a method for deriving multi-hop root-cause labels for retail stockouts directly from operational data, using the hour at which a stockout begins to distinguish supply-side from demand-side failure. Profiling of 181,435 stockout events shows this onset distribution to be bimodal, with 7.8% of stockouts present at store opening and a further concentration during the evening demand peak. Because these labels are derived rather than manually assigned, a labelled corpus of substantially greater scale than existing hand-annotated studies can be constructed from public data, with human annotation reserved for validating a stratified sample.
>
> Building on this, the work reframes the censored-demand phenomenon — in which a stockout suppresses recorded sales and thereby depresses subsequent replenishment — as a multi-step causal tracing problem rather than a forecasting correction, and evaluates whether a constrained language model can recover such chains. The framework deliberately restricts the language model to ranking, explanation and abstention, with causal structure established through temporal precedence and statistical testing, in response to published concerns regarding language models' causal reasoning capability.
>
> The evaluation design extends beyond accuracy to include explanation faithfulness, measured by requiring every generated claim to cite a verifiable graph edge; abstention behaviour on cases that cannot be attributed; and transfer to unseen cities and an unseen time period. The temporal transfer test addresses whether learned causal structure remains valid as conditions change, a question that appears to have received limited attention in this application area.
>
> An empirical finding already obtained is that raw operational covariates — discount level, promotion status and rainfall — do not discriminate between supply-side and demand-side stockouts, with measured means of 0.911, 0.911 and 0.916 for discount across supply failures, demand-driven stockouts and unaffected days respectively. This necessitates the use of entity-relative deviation features throughout and is reported as a methodological finding in its own right.

*Note: claims regarding absence of prior work require the literature verification set out in Section 14 before inclusion in a submitted thesis.*

---

## 12. Thirty-to-Sixty Second Viva Answer

> "The problem is that supply chain systems tell you *what* went wrong — a shop ran out of stock — but not *why*, and the real reason is usually several steps back.
>
> The main obstacle to researching this is that there's no answer key. To test whether a system found the right cause, you need to know the right cause, and that normally means someone hand-labelling cases, which doesn't scale.
>
> What I found is that the *timing* gives it away. If a store opens at six in the morning already out of stock, nobody bought it — supply failed. If it runs out at five in the afternoon after selling unusually fast, that's demand. I measured this across the dataset and the pattern is clearly bimodal — about 8% at opening, with a separate peak in the evening.
>
> That let me build labels automatically for thousands of real cases rather than a few hundred by hand. On top of that I evaluate things this field usually doesn't: how often the AI invents its evidence, whether it knows when to stay quiet, and whether what it learned still works in cities and months it never saw."

---

## 13. Two-to-Three Minute Viva Answer

> "Let me start with the practical problem. A supply chain manager gets a report saying a store ran out of stock. That tells them something happened, but not what to do about it. The cause could be a failed delivery, a demand surge, chronic under-ordering, or a forecasting error — and each needs a completely different response.
>
> The real difficulty is that causes are usually several steps removed from the symptom. So I'm treating this as a multi-hop problem: trace backwards through a chain of connected events rather than identifying a single cause.
>
> Now, the reason this hasn't been properly researched is a practical one. To evaluate any diagnostic system you need to know the true answer, and in supply chains that normally means expert hand-labelling. That doesn't scale, so studies end up with small private datasets and nobody can compare results.
>
> My main contribution addresses that. I found the timing of a stockout indicates its cause. A store that opens already empty didn't sell out — it wasn't restocked. A store that runs out at five in the afternoon, after selling faster than it normally does, ran out because of demand. I measured this across 181,435 stockout events and it's clearly bimodal — 7.8% at opening hour, with a separate concentration in the evening rush. That means labels can be derived arithmetically, and human annotation is only needed to validate a sample.
>
> The second contribution is what I'm tracing. This dataset was published to study 'censored demand' — when a store runs out, the till can't record the customers who walked away, so recorded sales under-state real demand, so the next order is too small, so it runs out again. That's a six-step loop. It's studied as a forecasting problem; I'm treating it as a diagnostic chain to be traced and explained, which as far as I can tell hasn't been done.
>
> On the GenAI side, I'm deliberately *not* asking the model to discover causality — there's published criticism that language models don't genuinely reason causally. Structure comes from time-ordering and statistical testing. The model ranks candidate paths, explains them in business language, and can decline. And because every claim must cite a specific graph edge, I can automatically check how often it fabricates evidence — which is a number this literature rarely reports.
>
> Finally, evaluation. Beyond accuracy, I test on cities the system never saw and on a later time period it never saw. That last one asks whether causal structure drifts — a question that matters for anyone deploying this, and one I haven't found addressed in this area.
>
> I should be clear that the experiments aren't run yet, so I'm not claiming performance results. And I'd want to verify the 'no prior work' claims against a systematic search before putting them in writing."

---

## 14. Claims That Require Literature Verification

**None of the following may appear in the thesis until verified by systematic search.**

| Claim as currently phrased | Required verification | Suggested search terms |
|---|---|---|
| "No public benchmark exists for multi-hop supply chain RCA" | Systematic search of benchmark and dataset papers | *supply chain root cause benchmark*, *disruption diagnosis dataset*, *stockout causal labels* |
| "Censored demand has not been framed as an RCA problem" | Search intersection of the two literatures | *censored demand*, *demand truncation*, *stockout root cause*, *causal tracing retail* |
| "Explanation faithfulness is rarely measured in supply chain GenAI" | Review recent LLM-in-SCM papers for faithfulness metrics | *LLM supply chain faithfulness*, *hallucination supply chain*, *grounded explanation logistics* |
| "Temporal drift of causal structure is unexamined in this domain" | Search causal-transfer and concept-drift literature in SCM | *causal drift*, *temporal transfer causal graph*, *concept drift supply chain* |
| "Abstention is not reported in comparable systems" | Review selective-prediction work in applied domains | *selective prediction*, *abstention*, *reject option*, *know what you don't know* |
| "No prior work traces disruptions across multiple hops" | **Already contradicted by the proposal's own Table 1** | Must be replaced with the narrower formulation in Section 4 |

**Recommended safe phrasing** where verification is incomplete:

- *"To the best of our knowledge, and based on the literature reviewed…"*
- *"We are not aware of prior work that…"*
- *"This appears to be underexplored in the reviewed literature…"*

Avoid entirely: *"first ever"*, *"no previous research has"*, *"the only framework that"*.

---

## 15. Possible Overclaiming or Weak Novelty

Applying the self-review questions honestly.

### Should NOT be presented as novelty

| Item | Why not |
|---|---|
| Using a knowledge graph | Established technique, widely used in this domain |
| Using an LLM | Ubiquitous; using one is not a contribution |
| Using Python, Neo4j, LangChain | Tool choice is never novelty |
| Using FreshRetailNet-50K | A public dataset; using it is not novel. The *annotation strategy* is the contribution |
| Combining KG + LLM | Common architecture (GraphRAG). Only the *constraint structure* is arguably distinctive |
| Statistical association testing | Standard method |
| Applying to grocery retail | Application-level contribution only |
| Better scores than baselines | Would be an empirical result, not methodological novelty |

### Risks of overclaiming to guard against

| Risk | Assessment | Mitigation |
|---|---|---|
| **"Multi-hop" may be overstated** | Chains are 3–6 hops within a single dataset. The topic proposal implies chains spanning suppliers, logistics and retail — which the data cannot support | State the actual chain scope explicitly. Do not imply cross-tier tracing |
| **The GenAI contribution may prove minimal** | If graph traversal alone matches the full system, the LLM adds explanation but not accuracy | The design detects this. Report it plainly if it occurs |
| **Single-hop may perform as well** | Untested. If true, the central premise weakens considerably | ABL-01 tests this directly. Must be reported either way |
| ~~Ground-truth rule rests on an unverified assumption~~ | ✅ **RESOLVED.** Checked on 4.5M rows: 35.29% of stores opening empty are restocked mid-day | Class split into `REPLENISHMENT_FAILURE` (82,683) and `LATE_REPLENISHMENT` (17,228). Reported as a validated correction |
| ~~Feedback-loop case count unknown~~ | ✅ **RESOLVED.** 11,303 cases across 875 stores and all 18 cities, mean duration 15.29 hours | Confirmed sufficient. Headline result stands |
| **Conceptual taxonomy is minor** | The six-class root-cause scheme is useful but not theoretical novelty | Present as a working classification, not a theoretical contribution |

### Honest overall position

The strongest and most defensible contribution is **the benchmark construction method** — deriving labels from failure timing. It is measured, reproducible, and solves a real bottleneck.

The **evaluation breadth** is the second strongest, and is fully within the candidate's control to deliver.

The **GenAI reasoning contribution is the least certain**, because it depends on an experimental outcome not yet known. The research design is sound either way, but the thesis narrative should not be built on an assumption that the language model will prove essential.

---

## 16. Final Research Contribution Summary

**What was already known:**
Supply chains generate large volumes of operational data. AI can forecast demand and optimise inventory effectively. Knowledge graphs can represent supplier relationships. Language models can generate fluent explanations. Stockouts suppress recorded demand — a known phenomenon with a name.

**What was missing:**
A way to establish the *true* root cause of a disruption at sufficient scale to evaluate diagnostic systems. Treatment of causation as a traceable chain rather than a single classification. Any measurement of whether AI-generated explanations are grounded or invented. Any evidence on whether learned causal relationships remain valid across locations and over time.

**What this research adds:**
A method for deriving root-cause labels from the timing of failure, enabling benchmark construction from public data without exhaustive annotation. A reframing of the censored-demand loop as a multi-step diagnostic target. An architecture that constrains the language model to ranking, explanation and abstention while making fabrication automatically detectable. An evaluation design covering faithfulness, abstention, calibration, and transfer to unseen locations and unseen time.

**What evidence supports it:**
Already measured — the bimodal onset distribution across 181,435 stockout events (7.8% at opening, 28.5% at the evening peak), and the negative finding that raw covariates do not discriminate between causes (0.911 / 0.911 / 0.916). Structural evidence — the dataset contains 18 cities and 90 days, sufficient for both hold-out designs. Not yet obtained — all model performance, faithfulness and transfer results.

**Why the contribution matters:**
If diagnostic systems in this domain are to be compared and improved, the field needs a shared answer key. This research proposes a way to build one cheaply and reproducibly. Independently of whether the particular AI architecture proves superior, the labelling method and evaluation design are reusable by others — which is arguably the more durable contribution.

---

## Immediate Actions Before These Claims Are Finalised

| # | Action | Time | Why it is blocking |
|---|---|---|---|
| 1 | ~~Verify mid-day restocking~~ | ✅ **DONE** | Resolved — class split into two |
| 2 | ~~Count feedback-loop cases~~ | ✅ **DONE** | 11,303 confirmed |
| 3 | Run the literature searches in Section 14 | 1–2 days | All "not previously done" phrasing depends on them |
| 4 | ~~Add the majority-class baseline~~ | ✅ **DONE** | Floor = 26.64% |

**Items 1, 2 and 4 were completed on 25 September 2026.** The two strongest novelty claims are no longer provisional: the onset signal is confirmed (and refined into a two-way split), the feedback loop has 11,303 instances, and the majority-class floor is measured at 26.64%. **Item 3 — the literature searches — remains outstanding and blocks all 'not previously done' phrasing.**
