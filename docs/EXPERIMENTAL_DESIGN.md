# Experimental Design

## Multi-Hop Root Cause Analysis for Supply Chain Disruptions

**Purpose:** defines every experiment, what is held constant, what is measured, and how results are tested for significance.
**Companion to:** `END_TO_END_FLOW.md` · `BUILD_PLAN.md` · `METHODOLOGY.md`

---

## 1. Design Type

**Controlled comparative experiment, within-subjects (paired).**

Every method is evaluated on **exactly the same test cases**. This is the single most important design decision: because the cases are identical across methods, differences in score cannot be blamed on an easier sample, and you can use paired statistical tests, which are far more sensitive than unpaired ones at small sample sizes.

```
Frozen test set  →  run through 5 methods  →  same metrics  →  paired comparison
```

**Research approach:** quantitative, positivist. All claims are settled by numbers on a frozen benchmark, not by argument.

---

## 2. Research Questions → Experiments

| RQ | Question | Experiments | Primary metric |
|---|---|---|---|
| **RQ1** | Can a valid causal knowledge graph be built from operational records? | Graph validation (no run) | Edge precision/recall vs gold, silver–gold agreement, κ |
| **RQ2** | Does multi-hop graph reasoning beat simpler approaches? | EXP-01 → EXP-05 | Localisation acc@1, Path F1 |
| **RQ3** | Are the explanations faithful and self-aware? | All EXP | Grounding rate, ECE, abstention P/R |
| **RQ4** | Does one framework generalise across supply chain domains? | EXP-05, 06, 07 | Full metric suite per domain |

Every RQ is answered by a number produced by code. None is answered by discussion alone.

---

## 3. Master Experiment Table

### 3.1 Main Comparison — Domain L3 (Retail), the primary study

| ID | Method | Graph? | LLM? | What it isolates |
|---|---|---|---|---|
| **EXP-00** | **Majority class** | ✗ | ✗ | **The floor — measured at 26.64%. No result below this is meaningful** |
| **EXP-01** | Flat LLM | ✗ | ✓ | Baseline reasoning with no structure at all |
| **EXP-02** | Naive vector RAG | ✗ | ✓ | Whether *similarity* retrieval is enough |
| **EXP-03** | Statistical only | ✓ | ✗ | Whether the LLM adds anything |
| **EXP-04** | Graph traversal only | ✓ | ✗ | Whether reasoning beats mechanical path-picking |
| **EXP-05** | **Proposed framework** | ✓ | ✓ | **The thesis** |

**Reading the design:** EXP-01 and EXP-02 remove the graph → they test whether structure matters. EXP-03 and EXP-04 remove the LLM → they test whether generative reasoning matters. EXP-05 has both. If EXP-05 does not beat EXP-04, the GenAI component is decorative and you must report that.

### 3.2 Generalisation — RQ4

| ID | Domain | Symptom | Candidate causes | Ground truth |
|---|---|---|---|---|
| **EXP-06** | L2 Logistics (LaDe) | Late delivery | Courier overload · area congestion · station backlog · distance | Excess decomposition |
| **EXP-07** | L1 Supplier network | Firm disrupted | Which upstream firm, via which path | Exact graph reachability |

EXP-06 and EXP-07 run the **unmodified EXP-05 engine**. Any change required to make them work is recorded and reported — that record *is* the answer to RQ4.

### 3.3 Ablations — which components actually earn their place

Applied to EXP-05 only, one change at a time.

| ID | Change | Tests |
|---|---|---|
| ABL-01 | `max_hops = 1` | Is multi-hop actually needed, or is single-hop enough? |
| ABL-02 | `max_hops = 2` | How much depth is required? |
| ABL-03 | `max_hops = 3` | " |
| ABL-04 | Temporal precedence filter OFF | Value of enforcing cause-before-effect |
| ABL-05 | Ontology filter OFF | Value of the declared domain prior |
| ABL-06 | Statistical weights OFF (uniform) | Value of edge significance testing |
| ABL-07 | Abstention OFF (always answer) | Cost of forcing an answer |
| ABL-08 | Larger model (120B) instead of API | Can a small local model do this? |
| ABL-09 | Beam width 5 / 20 / 50 | Search breadth vs accuracy trade-off |

**ABL-01 is the most important experiment in the thesis after EXP-05.** If single-hop performs as well as five-hop, your central premise is wrong and you need to know in Week 7, not at viva.

---

## 4. Variables

### 4.1 Independent (deliberately changed)

| Variable | Levels |
|---|---|
| Method | Flat LLM · Vector RAG · Statistical · Traversal · Proposed |
| Domain | L3 Retail · L2 Logistics · L1 Supplier |
| Hop budget | 1 · 2 · 3 · 5 |
| Filters | temporal on/off · ontology on/off · weights on/off |
| Abstention | enabled / disabled |
| Model | API model · local 7B |
| Beam width | 5 · 20 · 50 |

### 4.2 Dependent (measured)

| Group | Metrics |
|---|---|
| **Accuracy** | Localisation acc@1, acc@3 · Path precision / recall / F1 / F2 · Exact path match |
| **Structure** | Directional accuracy · Hop completeness |
| **Faithfulness** | Grounding rate (hallucinated-edge rate) · Evidence coverage |
| **Self-awareness** | Abstention precision / recall · Calibration error (ECE) |
| **Retrieval** | recall@k |
| **Human** | Expert plausibility rating 1–5 (κ reported) |
| **Efficiency** | Latency (s) · Tokens · Cost (USD) |

### 4.3 Controlled (held constant across every run)

| Held constant | Value |
|---|---|
| Test set | Frozen gold set — **identical cases for every experiment** |
| Random seed | 42 |
| Temperature | 0.0 |
| Model version | Pinned in `config/model.yaml`, never changed mid-study |
| Prompt template | Versioned; a change means a new experiment ID |
| Thresholds | **Frozen 25 Sep 2026** in `config/thresholds.yaml` (surge_z 1.0, chronic_freq_7d 0.3). Selected from 12 configurations against criteria declared in advance |
| Ontology | Frozen Week 3 |
| Hardware / environment | Recorded in run metadata |

> **Freeze discipline.** Once the gold set and thresholds are frozen, they do not change. Adjusting a threshold after seeing results is the most common accidental form of cheating in student projects, and it silently invalidates every number that follows.

---

## 4b. Two Evaluation Tasks

Chain depth varies substantially across the corpus, so a single aggregate figure would overstate multi-hop performance. Evaluation is therefore split into two tasks, reported separately. *(Decision record: `DECISION_LOG.md` D-003.)*

| | **Task A — Root Cause Localisation** | **Task B — Chain Reconstruction** |
|---|---|---|
| Corpus | 310,339 attributable cases | 150,423 cases with ≥3 hops (48.47%) |
| Question | Does it name the right cause? | Does it recover the full path? |
| **Majority floor** | **26.64%** | **46.28%** |
| Metrics | acc@1, acc@3, macro-F1, per-class | path P/R/F1/F2, exact match, direction, hop completeness |

Measured depth distribution across attributable cases:

| Band | Cases | Share |
|---|---:|---:|
| ≤2 hops | 159,916 | 51.53% |
| 3 hops | 46,324 | 14.93% |
| ≥4 hops | 104,099 | 33.54% |

Mean depth 2.66 hops; maximum 6. **Every metric in both tasks is additionally reported stratified by depth band.**

> The multi-hop claim belongs to Task B. Task A is a classification problem and is labelled as such. This also makes ABL-01 interpretable: a single-hop system should do well on Task A and poorly on Task B.

---

## 5. Test Sets

*(Decision record: `DECISION_LOG.md` D-004.)*

*Superseded by `DECISION_LOG.md` D-007: at 200 cases the gold set is the primary evaluation set.*

| Set | Size | Stratification | Role | Floor |
|---|---|---|---|---|
| **Gold** | **200** | **Class + depth** | **Primary evaluation** — all methods, ablations, plus label validation and κ | **21.50%** (A) / **28.00%** (B) |
| Silver test *(optional)* | 2,000 | Natural | Enhancement only — raises detectable effect to d≈0.09 | 26.64% / 46.28% |
| **Ambiguous** | 200 of 41,400 | — | Abstention evaluation only | — |
| **Synthetic** | As needed | — | Ablations and stress tests only | — |

**Why 200 cases is sufficient.** Only the *evaluation* is constrained by annotation effort. The causal graph is built from all 310,339 rule-labelled cases at zero annotation and zero LLM cost. A small evaluation set does not imply a small study. Silver-label accuracy — agreement between derived labels and the blind annotations — is reported and **caps** achievable performance.

**Four mandatory reporting conditions:**

1. Every results table states its evaluation set **and** its floor.
2. Silver-label accuracy **caps** achievable performance on the silver set. If gold validation shows labels are 85% accurate, no system can exceed ~85% there — report that ceiling alongside every silver result.
3. Gold results are reported separately and never pooled with silver.
4. Per-class gold figures are **not** representative of deployment frequency and must be labelled accordingly.

**Gold set stratification** — equal, so every class has adequate n for per-class measurement. Proportional allocation was rejected because it leaves the rarest class with only 11 cases:

Stratified by **class and depth together** (D-007), so Task B remains viable:

| Stratum | Available | Gold | Hops | Task |
|---|---:|---:|---:|---|
| CHRONIC_UNDERSTOCK | 71,308 | 25 | 1 | A |
| REPLENISHMENT_FAILURE *(non-feedback)* | 73,140 | 25 | 2 | A |
| LATE_REPLENISHMENT *(non-feedback)* | 15,468 | 25 | 2 | A |
| DEMAND_SURGE_UNEXPLAINED | 46,324 | 35 | 3 | A+B |
| DEMAND_SURGE_WEATHER | 23,183 | 35 | 4 | A+B |
| DEMAND_SURGE_PROMO | 69,613 | 35 | 4 | A+B |
| **FEEDBACK_LOOP** | 11,303 | 20 | 6 | A+B |
| **Total** | | **200** | | |

Task A = 200 cases (floor 21.50%). Task B = 125 cases (floor 28.00%).
Budget: 53 annotation hours · 2,400 LLM calls · ≈7.2M tokens.

> ⚠️ **Two different floors, and you must not confuse them.** Because the gold set is *equally* stratified, a majority-class guess scores **16.7%** on it (1 of 6). On the natural distribution the floor is **26.64%**. Report gold-set metrics against 16.7% and silver/natural-distribution metrics against 26.64%, and label every table with which is being used.

Chain lengths are balanced within each stratum so that short and long chains are both represented.

### Sample size, stated honestly

### Power, stated honestly

| Comparison | n | Detectable effect (80% power) |
|---|---:|---|
| Task A | 200 | d ≈ 0.28 |
| Task B | 125 | d ≈ 0.36 |

**EXP-05 versus the naive baselines (EXP-00/01/02) should be clearly measurable. EXP-05 versus EXP-04 will only reach significance if the difference is substantial.** Stated in the thesis rather than discovered at viva.

### Near-tie subset (D-006)

A case is a **near-tie** when the top two candidate paths differ in weight by **less than 0.10**. Accuracy on this subset is reported separately for every method. If EXP-05 beats EXP-04 on near-ties but not overall, the finding is precise: generative reasoning adds discrimination where statistical evidence is ambiguous, not raw accuracy throughout.

### Leakage discipline (D-005)

| Evaluation | Baselines from | Graph from |
|---|---|---|
| Main | All days except test cases | All cases except test set |
| Temporal hold-out | **Days 1–60 only** | Days 1–60 only |
| Spatial hold-out | Each store's own history | **Cities 1–12 only** |

No baseline function may compute statistics over its full input by default; an explicit `fit_mask` is required.

### Drift versus label noise (D-010)

At least **40 of the 200 gold cases are drawn from the held-out final month**. A performance drop may be attributed to causal drift **only if** label accuracy is shown to be stable across periods. If it also declines, the result is reported as confounded.

### Retrieval fan-out cap (D-011)

Expansion from any single node is capped at its **50 highest-weighted incoming edges**, because city-level context nodes (e.g. precipitation) connect to thousands of store-level nodes. `recall@k` is reported with and without the cap at the Week 4 gate.

---

## 6. Execution Protocol

How exactly one experiment runs:

```
1. Load frozen test set          (same file, every time)
2. Load experiment config        (config/exp_05.yaml)
3. For each test case:
     a. Run the method's pipeline
     b. Capture: output, path, latency, tokens, errors
     c. Save the individual result immediately   ← enables resume
4. Compute per-case metrics
5. Aggregate → mean, median, SD, bootstrap CI
6. Write to results/metrics/EXP-05_seed42.csv
7. Append run metadata (git commit, model version, timestamp)
```

**Three seeds per generative condition.** EXP-01, 02, 05, 06, 07 and all ablations using an LLM run three times with different seeds; report mean and variance. **A single-run LLM number is not evidence.** EXP-03 and EXP-04 are deterministic and run once.

**Checkpointing.** Results are written per case, not per experiment. If a run dies at case 87, it resumes at 88 rather than restarting.

### Config file format

```yaml
# config/exp_05.yaml
experiment_id: EXP-05
name: Proposed framework — graph + multi-hop + LLM
domain: L3
use_graph: true
use_llm: true
max_hops: 5
beam_width: 20
min_edge_weight: 0.1
abstention: true
model: openai/gpt-oss-20b
temperature: 0.0
seeds: [42, 43, 44]
test_set: data/processed/gold_v1.parquet
```

Nothing experimental is hard-coded. Changing a parameter means writing a new config file with a new ID, never editing an old one.

---

## 7. Statistical Analysis Plan

Because every method sees identical cases, all comparisons are **paired**.

| Comparison | Data type | Test | Why |
|---|---|---|---|
| acc@1, two methods | Binary per case | **McNemar's test** | Correct for paired binary outcomes |
| acc@1, all five methods | Binary per case | **Cochran's Q** | Extension of McNemar to >2 conditions |
| Path F1, two methods | Continuous per case | **Wilcoxon signed-rank** | Paired, no normality assumption |
| Path F1, all five methods | Continuous per case | **Friedman test**, then **Nemenyi** post-hoc | Non-parametric repeated measures |
| Any point estimate | Any | **Bootstrap percentile CI** (10,000 resamples) | Gold *n* is small; CIs beat bare numbers |
| Inter-rater agreement | Categorical | **Cohen's κ** (2 raters) / **Fleiss' κ** (3+) | Standard for annotation reliability |

**Multiple comparisons.** You are running four baseline-vs-proposed comparisons on the same data. Apply **Holm–Bonferroni** correction and report both raw and adjusted p-values.

**Reporting rule:** every headline number appears as `mean [95% CI]`, never as a bare point estimate. Effect sizes accompany p-values — statistical significance without effect size is not a finding.

---

## 8. Results Tables

### 8.1 Main comparison (RQ2, RQ3) — L3 Retail, gold set, n = 150, 3 seeds

| ID | Method | acc@1 | acc@3 | Path F1 | Direction | Grounding | ECE | Latency | Cost |
|---|---|---|---|---|---|---|---|---|---|
| EXP-01 | Flat LLM | | | | | | | | |
| EXP-02 | Vector RAG | | | | | | | | |
| EXP-03 | Statistical only | | | | | n/a | n/a | | |
| EXP-04 | Traversal only | | | | | n/a | n/a | | |
| **EXP-05** | **Proposed** | | | | | | | | |

*All values mean [95% CI]. Bold = best. Significance vs EXP-05 marked \* (p<0.05 Holm-adjusted).*

### 8.2 Generalisation (RQ4)

| ID | Domain | Cases | acc@1 | Path F1 | Grounding | Engine changes required |
|---|---|---|---|---|---|---|
| EXP-05 | L3 Retail | 150 | | | | — (reference) |
| EXP-06 | L2 Logistics | 150 | | | | |
| EXP-07 | L1 Supplier | 150 | | | | |

### 8.3 Ablations

| ID | Removed / changed | acc@1 | Δ vs EXP-05 | Conclusion |
|---|---|---|---|---|
| ABL-01 | max_hops = 1 | | | |
| ABL-04 | Temporal filter off | | | |
| ABL-05 | Ontology off | | | |
| ABL-06 | Weights off | | | |
| ABL-07 | Abstention off | | | |
| ABL-08 | Larger model (120B) | | | |

### 8.4 Abstention (RQ3)

| ID | Abstention P | Abstention R | False-answer rate on ambiguous cases |
|---|---|---|---|
| EXP-05 | | | |
| ABL-07 | n/a | n/a | (forced answers — expect high) |

---

## 9. Validity

### Internal validity — is the comparison fair?

| Threat | Control |
|---|---|
| Different methods see different data | Identical frozen test set for every run |
| Threshold tuning after seeing results | Thresholds frozen Week 2, pre-registered |
| Gold labels influenced by the model | Annotators blind to model output *and* to silver labels |
| LLM run-to-run variance | 3 seeds, variance reported, temperature 0.0 |
| Test set contamination | Rules never tuned to match gold; silver–gold agreement reported as-is |

### External validity — does it generalise?

| Limitation | Honest statement for the thesis |
|---|---|
| Retail data is 90 days, one company | No seasonal claims; day-of-week effects only |
| Logistics data is 15 days, 3 cities | Granger limited to lag 3; report if unstable |
| Supplier layer has no real events | Topology is real, the shock is simulated — labelled throughout |
| Three datasets share no keys | No cross-dataset causal claim is made anywhere |

### Construct validity — are you measuring what you claim?

Grounding rate measures *citation validity*, not truth: a model can cite a real edge and still explain it badly. This is why expert plausibility ratings run alongside the automated metrics rather than instead of them.

---

## 10. What Counts as Success

The thesis succeeds if it answers its questions honestly — not if the proposed method wins.

| Outcome | Verdict |
|---|---|
| EXP-05 beats all four baselines significantly | Strong positive result |
| EXP-05 beats EXP-01/02 but ties EXP-04 | **Publishable and honest** — the graph matters, the LLM adds explanation not accuracy. Report it plainly. |
| EXP-05 ties everything | Negative result. Report it, analyse why, still a valid thesis. |
| ABL-01 (single-hop) matches EXP-05 | Multi-hop unnecessary in this domain — an important finding, reported not hidden. |
| Grounding rate is low | A real safety finding about GenAI in supply chain diagnosis. Valuable. |

**A hidden negative result fails. A reported one passes.** Design the write-up so that every outcome above has a place to go.

---

## 11. Experiment Schedule

| Week | Runs | Gate |
|---|---|---|
| W4 | Retrieval recall@k measured | 🚦 Is the answer retrievable? |
| W6 | EXP-01, 02, 03, 04 implemented and run | Baselines exist |
| W7 | EXP-05 · EXP-06 · EXP-07 · all ablations, 3 seeds | 🚦 Do results exist? |
| W8 | Expert ratings · statistical tests · figures | Results chapter complete |

**If W7 runs out of time:** drop ablations before baselines, and drop EXP-07 before EXP-06. Keep EXP-01 through EXP-05 intact — that set alone answers RQ2 and RQ3 and constitutes a complete thesis.
