# Dataset Selection and Justification

## GenAI-Based Multi-Hop Root Cause Analysis for Supply Chain Disruptions

**Purpose:** a formal justification of why FreshRetailNet-50K is adopted as the primary evaluation dataset, why the remaining two datasets cannot support the study's core requirements, and what role each retains in reduced scope.

**Audience:** supervisor and examiners.

---

## 1. Why a Selection Justification Is Needed

The topic submission proposed three datasets. Detailed profiling of all three has since been carried out, and the results show that the three are not interchangeable candidates for the same role. They differ fundamentally in whether they can support causal analysis at all.

This document therefore does two things. It states the requirements a dataset must satisfy for this particular research design, and it assesses each dataset against those requirements using measured evidence rather than description.

The conclusion is that one dataset satisfies all requirements, and the other two fail on requirements that are not negotiable for a causal study. They are consequently retained in reduced, clearly-scoped roles rather than as co-equal evaluation sets.

---

## 2. Requirements for a Multi-Hop Causal RCA Dataset

A study that claims to trace *chains of causation* imposes stricter requirements than a study that predicts an outcome. The following ten criteria follow directly from the research questions.

| # | Requirement | Why it is necessary |
|---|---|---|
| **R1** | **Directly observed symptom** | If the outcome must be inferred by an arbitrary threshold, every result inherits that arbitrary choice |
| **R2** | **Derivable ground truth** | Root causes must be establishable without exhaustive manual annotation, or the study cannot be completed in the available time |
| **R3** | **Fine temporal resolution** | Causal precedence requires demonstrating that the cause occurred *before* the effect |
| **R4** | **Sufficient temporal extent** | Baselines, day-of-week effects and lagged testing require repeated observations per entity |
| **R5** | **Candidate causes co-located** | Plausible root causes must exist in the same records, not require external joins |
| **R6** | **Genuine multi-hop depth** | Chains of three or more *observed* hops must exist, not be constructed by the researcher |
| **R7** | **Entity hierarchy** | Conditional baselines require repeated observations of the same entity |
| **R8** | **Statistical power** | Enough cases per root-cause class to support significance testing |
| **R9** | **Internal generalisation capacity** | Ability to hold out unseen entities or time periods for validity testing |
| **R10** | **Data integrity** | Complete, usable fields without fatal nulls |

**R1, R2, R3 and R6 are non-negotiable.** A dataset failing any of these cannot support a causal multi-hop study regardless of its other strengths.

---

## 3. Assessment: FreshRetailNet-50K (Adopted)

**Source:** Dingdong Inc., published on Hugging Face, CC-BY-4.0
**Scale:** 4,500,000 rows × 19 columns; approximately 108 million hourly observations

### 3.1 Evidence against each requirement

| # | Requirement | Evidence | Verdict |
|---|---|---|---|
| R1 | Observed symptom | `hours_stock_status` records availability **hour by hour**. The symptom is recorded, not inferred | ✅ Fully satisfied |
| R2 | Derivable ground truth | Stockout onset hour attributes cause arithmetically (§3.2) | ✅ Fully satisfied |
| R3 | Temporal resolution | 24 hourly values per row; exact ordering of events within a day | ✅ Fully satisfied |
| R4 | Temporal extent | 90 days (2024-03-28 → 2024-06-25); ~13 observations of each weekday | ✅ Satisfied |
| R5 | Causes co-located | Precipitation, temperature, humidity, wind, discount, promotion flag and holiday flag all present on the same row | ✅ Fully satisfied |
| R6 | Multi-hop depth | Six-hop censored-demand feedback chain documented in the dataset's own design | ✅ Fully satisfied |
| R7 | Entity hierarchy | 18 cities · 898 stores · 865 products · 3-level category taxonomy | ✅ Fully satisfied |
| R8 | Statistical power | 1,992,006 rows contain a stockout; approx. 5–8% qualify as disruption-grade | ✅ Fully satisfied |
| R9 | Generalisation capacity | 18 cities enable spatial hold-out; 90 days enable temporal hold-out | ✅ Fully satisfied |
| R10 | Integrity | Zero nulls in `dt` and `sale_amount`; arrays complete | ✅ Fully satisfied |

**Result: 10 of 10 requirements satisfied.**

### 3.2 The decisive property — ground truth without annotation

The single most important finding from profiling is that **the hour at which a stockout begins discriminates between structurally different causes.**

Measured distribution of stockout onset hour (400,000-row sample; 181,435 stockout rows):

| Onset hour | Share | Causal interpretation |
|---|---|---|
| **06:00 — store opening** | **7.8%** | Store opened already empty — overnight replenishment failed |
| 07:00–09:00 | 7.0% | Early depletion |
| 10:00–15:00 | 38.7% | Progressive midday depletion |
| **16:00–18:00** | **28.5%** | Evening demand peak |
| 19:00–22:00 | 18.0% | Late depletion |

The distribution is bimodal, with a spike at opening and a second peak during the evening rush. These two modes correspond to **supply-side** and **demand-side** failure respectively, and they are separable without human judgement.

This property is what makes the study feasible. It converts what would otherwise require thousands of hours of expert annotation into a derivable label, allowing a benchmark of meaningful scale to be constructed within the project timeframe. Human annotation is then reserved for a stratified validation sample rather than for the entire corpus.

### 3.3 Alignment with the research question

The topic submission states that a stockout *"may also be linked to a supplier delay, late shipment, low warehouse inventory, or an earlier planning decision."* All four named causes are directly observable in this dataset:

| Cause named in the proposal | Observable as | Detection basis |
|---|---|---|
| Supplier delay / late shipment | Replenishment failure | Stockout present at opening hour |
| High demand | Demand rate surge | Pre-onset sales rate vs the series' own baseline |
| Low warehouse inventory | Chronic understock | Rolling 7-day stockout frequency without rate elevation |
| Earlier planning decision | Understated forecast | Censored demand on day *d* depressing replenishment on *d+1* |

The research question posed in the submitted proposal is therefore answerable within this single dataset. No cross-dataset integration is required to address it.

### 3.4 Acknowledged limitations

| Limitation | Consequence | Mitigation |
|---|---|---|
| 90-day window | No seasonal analysis possible | Restrict claims to day-of-week effects; state explicitly |
| Single retailer, single country | Findings are organisation-specific | Spatial and temporal hold-outs test internal generalisation |
| 44.3% of rows contain a stockout | Stockouts are routine operations, not disruptions | Disruption defined relative to each series' own 90th percentile, reducing positive cases to ~5–8% |
| Raw covariates weakly discriminative | Absolute values cannot separate causes | All features expressed as deviation from entity-specific baselines |

The fourth limitation warrants emphasis because it was established empirically rather than assumed:

| Measured mean | Supply failure | Demand-driven | Clean day |
|---|---|---|---|
| `discount` | 0.911 | 0.911 | 0.916 |
| `activity_flag` | 0.422 | 0.426 | 0.391 |
| `precpt` | 3.06 | 3.22 | 3.20 |

These values are effectively indistinguishable. Any model consuming raw covariates would be unable to separate the classes. This finding directly determines the feature engineering approach and is reported as a methodological contribution in its own right.

---

## 4. Assessment: LaDe (Excluded from Primary Evaluation)

**Source:** Cainiao Network, SJTU-TES repository
**Scale:** 472,419 orders × 15 columns

### 4.1 Evidence against each requirement

| # | Requirement | Evidence | Verdict |
|---|---|---|---|
| R1 | Observed symptom | No lateness label exists. "Late" must be defined by an arbitrary researcher-chosen threshold | ❌ Fails |
| R2 | Derivable ground truth | No root-cause labels. Causal factors must be constructed by the researcher and then validated by annotation | ❌ Fails |
| R3 | Temporal resolution | Minute-level, but **timestamps carry no year** and only **two events exist per order** | ⚠️ Partial |
| R4 | Temporal extent | **15 days** (18 Mar – 1 Apr). Approximately two observations of each weekday | ❌ Fails |
| R5 | Causes co-located | No exogenous causes recorded. All candidate causes are aggregates the researcher computes from the same table | ⚠️ Partial |
| R6 | Multi-hop depth | **One measured interval per order.** Chains beyond two hops must be constructed, not observed | ❌ **Fails — critical** |
| R7 | Entity hierarchy | 3 cities · 134 stations · 1,870 couriers · 23,659 AOIs | ✅ Satisfied |
| R8 | Statistical power | 465,384 usable orders | ✅ Satisfied |
| R9 | Generalisation capacity | 3 cities and 15 days provide weak hold-out capacity | ❌ Fails |
| R10 | Integrity | `sign_lng` / `sign_lat` **100% null**; 1,360 null `typecode`; no year in timestamps | ❌ Fails |

**Result: 3 of 10 requirements satisfied; 2 of 4 non-negotiable requirements failed.**

### 4.2 The decisive objection — a single interval cannot yield multi-hop chains

This is the structural reason LaDe cannot serve as a primary dataset for *this particular* research question, and it is independent of data quality.

Each order records exactly two timestamps:

```
receipt_time  ──────────── one interval ──────────▶  sign_time
```

A delay is therefore a **single number**. There are no intermediate observed stages between collection and delivery — no depot scan, no sorting event, no handover, no out-for-delivery marker.

The consequence is that a chain such as

```
Station backlog → Courier overload → Dwell time increase → Late sign-off
```

is **not observed in the data**. Each intermediate node is a quantity the researcher derives from the same table by aggregation. The "chain" is a restatement of a single correlation between a computed aggregate and a computed duration, presented in multiple steps.

A multi-hop root cause analysis evaluated on such a chain would be measuring the researcher's own construction rather than a propagation path present in the data. For a thesis whose central claim concerns tracing causal chains, this is disqualifying.

By contrast, FreshRetailNet provides 24 sequential observations per record, so intermediate states (stock present → depleting → empty → recorded sales suppressed) are directly observed rather than assumed.

### 4.3 Supporting objections

**Temporal extent.** Fifteen days yields roughly two observations of each weekday. Day-of-week baselines are unstable at this sample size, and Granger testing is limited to a maximum lag of approximately three days, with poor reliability.

**Integrity failures.** The sign-off coordinate columns are entirely empty across all 472,419 rows, eliminating any measure of distance actually travelled — an obvious causal factor in delivery delay. Timestamps omit the year, requiring imputation before any temporal operation.

**Structural position.** LaDe records last-mile delivery from courier to consumer. This sits *downstream* of a retail store in the supply chain. It cannot, even in principle, be a causal antecedent of a store stockout, so it offers no path toward integration with the primary dataset.

**Annotation burden without offsetting benefit.** Because no ground truth is derivable, credible evaluation would require an independent gold set of comparable size to the primary dataset — approximately 40 additional hours of annotation — to support a domain that fails the multi-hop requirement regardless.

---

## 5. Assessment: Supply Chain Disruption Knowledge Graph (Excluded from Primary Evaluation)

**Source:** sara-almahri/supply-chain-disruption-monitoring
**Scale:** 17,474 edges · 6,495 firms

### 5.1 Evidence against each requirement

| # | Requirement | Evidence | Verdict |
|---|---|---|---|
| R1 | Observed symptom | **No events of any kind.** The dataset records relationships, never occurrences | ❌ **Fails — critical** |
| R2 | Derivable ground truth | No events means no observed causes. Ground truth obtainable only by simulation | ⚠️ Via simulation only |
| R3 | Temporal resolution | **No timestamps whatsoever** | ❌ **Fails — critical** |
| R4 | Temporal extent | No time dimension exists | ❌ **Fails — critical** |
| R5 | Causes co-located | No events, therefore no causes | ❌ Fails |
| R6 | Multi-hop depth | **1,154 firms are both supplier and customer; 1,117 firms have ≥3-hop downstream reach** | ✅ **Fully satisfied** |
| R7 | Entity hierarchy | 23 supplier industries · 57 supplier countries · 100 customer countries | ✅ Satisfied |
| R8 | Statistical power | 17,341 directed edges | ✅ Satisfied |
| R9 | Generalisation capacity | Structural hold-out feasible | ⚠️ Partial |
| R10 | Integrity | `Relationship2` and `Relationship3` are **constant across all rows**; `Relationship1` is 99.8% a single value | ❌ Fails |

**Result: 3 of 10 requirements satisfied; 3 of 4 non-negotiable requirements failed.**

### 5.2 The decisive objection — causality requires time

Causal inference rests on temporal precedence: to claim that A caused B, one must demonstrate that A preceded B. This dataset contains no timestamps, no event log, and no observations of anything occurring.

It records that *Vallourec SACA supplies Sonatrach Group*. It does not record that anything ever went wrong, when, or with what consequence.

Consequently:

- Temporal precedence cannot be established
- Granger causality cannot be computed
- Propagation cannot be observed
- No symptom exists to diagnose

Any root cause analysis performed on this data would consist of the researcher injecting a hypothetical failure and confirming that the system recovers the path the researcher defined. This is a valid *demonstration of framework capability*, and it is used as such in this study. It is not empirical evidence of disruption propagation, and it cannot support the thesis's primary claims.

### 5.3 Why it also cannot be bridged to the primary dataset

An early design option considered linking this network to FreshRetailNet through a shared semantic attribute such as industry sector. Profiling eliminated this option.

The supplier industries present are:

| Industry | Edges |
|---|---|
| Steel | 2,987 |
| Automotive | 2,913 |
| Chemicals | 2,785 |
| Electric Utilities | 1,823 |
| Oil & Gas Producers | 1,629 |
| Metals & Mining | 1,508 |
| Engineering & Construction | 1,202 |
| *(16 further heavy-industry categories)* | — |

**There is no food, agriculture, grocery, FMCG or perishable-goods industry in the dataset.** Geographic overlap exists — 1,357 Chinese firms are present — but a causal link from steel and petrochemical suppliers to a fresh-produce retailer is not defensible on any reading.

The two datasets describe different segments of the economy. No bridge is proposed, and none should be.

### 5.4 The genuine value this dataset retains

Its weakness on temporal criteria is matched by real strength on structural criteria, and this is why it is retained rather than discarded.

With 1,154 firms appearing on both sides of supplier relationships and 1,117 firms possessing three-hop downstream reach, the network exhibits **authentic multi-tier topology** — precisely the structure the topic description invokes when it refers to disruption spreading across tiers.

Critically, ground truth for propagation experiments is **computed rather than annotated**:

```
1. Select an origin firm with ≥3-hop downstream reach
2. Inject a disruption at that firm
3. Propagate over the REAL network edges
4. The affected set and the path to each affected firm are now known exactly
5. Present only the downstream symptom to the framework and measure recovery
```

The network is entirely real; only the shock is simulated, and this is labelled as such throughout. The experiment requires no human annotation and costs approximately three days of implementation.

This is an efficient and honest use of a dataset that cannot support the primary study.

---

## 6. Comparative Summary

| Requirement | FreshRetailNet | LaDe | Supplier KG |
|---|---|---|---|
| R1 Observed symptom | ✅ | ❌ | ❌ |
| R2 Derivable ground truth | ✅ | ❌ | ⚠️ |
| R3 Temporal resolution | ✅ | ⚠️ | ❌ |
| R4 Temporal extent | ✅ | ❌ | ❌ |
| R5 Causes co-located | ✅ | ⚠️ | ❌ |
| R6 Multi-hop depth | ✅ | ❌ | ✅ |
| R7 Entity hierarchy | ✅ | ✅ | ✅ |
| R8 Statistical power | ✅ | ✅ | ✅ |
| R9 Generalisation capacity | ✅ | ❌ | ⚠️ |
| R10 Integrity | ✅ | ❌ | ❌ |
| **Satisfied** | **10 / 10** | **3 / 10** | **3 / 10** |
| **Non-negotiable failures** | **0** | **2** | **3** |

### Key figures side by side

| Property | FreshRetailNet | LaDe | Supplier KG |
|---|---|---|---|
| Records | 4,500,000 | 472,419 | 17,474 |
| Time span | **90 days** | 15 days | **None** |
| Observations per record | **24 hourly** | 2 timestamps | 0 |
| Observed intermediate stages | **Yes** | **No** | **No** |
| Exogenous causes recorded | **7 variables** | 0 | 0 |
| Fatal null columns | 0 | 2 | 2 constant |
| Ground truth obtainable | **Derived** | Annotation only | Simulation only |
| Entities for hold-out | 18 cities, 90 days | 3 cities, 15 days | Structural only |

---

## 7. Decision and Scoping

### 7.1 Adopted roles

| Dataset | Role | Evaluation depth | Rationale |
|---|---|---|---|
| **FreshRetailNet-50K** | **Primary** | Full: derived silver labels, blind gold set, all experiments, all ablations, spatial and temporal hold-outs | Satisfies all ten requirements; only dataset with derivable ground truth |
| **Supply Chain KG** | Tertiary — structural demonstration | Propagation experiments with computed ground truth; no annotation | Authentic multi-tier topology at negligible cost |
| **LaDe** | Secondary — contingent | Rule-derived labels only, no gold set. Retained only if schedule permits | Highest implementation cost for weakest evidential return |

### 7.2 Generalisation without a second primary dataset

The principal argument for multiple datasets is demonstrating that the framework is not domain-bound — the criticism this study levels at prior work. That requirement is met within the primary dataset through two hold-out designs:

| Design | Construction | Question answered |
|---|---|---|
| **Spatial hold-out** | Build the causal graph on 12 cities; evaluate on 6 unseen cities | Does causal structure transfer across locations? |
| **Temporal hold-out** | Build on days 1–60; evaluate on days 61–90 | Is causal structure stable over time, or does it drift? |

Both use genuinely unseen data, require no additional annotation, and cost approximately one day each. The temporal hold-out in particular addresses a question absent from the existing literature: whether learned causal structure in supply chain systems remains valid as conditions change.

Combined with the supplier network propagation experiments, the study therefore evaluates generalisation across **unseen locations, unseen time periods, and a structurally distinct network** — without depending on datasets that fail the core requirements.

### 7.3 Threats to validity arising from this decision

| Threat | Assessment | Mitigation |
|---|---|---|
| Findings limited to one organisation and sector | Genuine and acknowledged | Stated explicitly in Scope and Limitations; no claim of cross-sector validity |
| Reduced apparent scope versus the submitted proposal | Presentational only | Scope is narrowed deliberately and justified; all three datasets retain a defined role |
| Single-domain evaluation may appear limited | Addressed | Three hold-out designs provide generalisation evidence within and beyond the primary dataset |
| Supplier-layer results are partly simulated | Genuine | Provenance labelled throughout; results reported separately and never as empirical propagation |

---

## 8. Conclusion

Profiling establishes that the three proposed datasets are not comparable candidates for the same role.

**FreshRetailNet-50K** satisfies all ten requirements. It uniquely permits root-cause labels to be derived from the data rather than annotated, which is what makes a benchmark of meaningful scale achievable within the project timeframe. It records the symptom directly, resolves events to the hour, contains the candidate causes in the same records, and exhibits a documented six-hop causal chain. It also answers the research question exactly as posed in the topic submission, without requiring integration with any other source.

**LaDe** fails the multi-hop requirement structurally. With only two timestamps per order, there are no observed intermediate stages, so any multi-hop chain would be a construction of the researcher rather than a propagation present in the data. Fifteen days of coverage and two entirely null coordinate columns compound the limitation. It is retained as a contingent secondary demonstration.

**The Supply Chain Knowledge Graph** contains no temporal dimension and no events, making causal precedence impossible to establish. It cannot support empirical causal analysis. It does, however, provide authentic multi-tier network topology in which propagation ground truth is computable rather than annotated, and it is retained for that purpose at low cost and with clearly labelled provenance.

The resulting design concentrates evaluation depth where the evidence supports it, retains a defined role for each proposed dataset, and states its limitations explicitly. This represents a stronger methodological position than distributing limited annotation capacity across three datasets, two of which cannot sustain the study's central claims.
