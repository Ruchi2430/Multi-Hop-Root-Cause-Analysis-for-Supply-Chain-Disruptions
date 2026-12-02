# Human Annotation Protocol

**Status:** Instrument built, annotation not yet started
**Registered under:** D-009 (annotator recruitment), D-004 / D-007 (gold set)
**Purpose:** Break the derived-label circularity that limits every Task A result

---

## 1. Why this is necessary

Every number in the study is currently scored against labels produced by a **deterministic rule** over six quantities: onset hour, stockout duration, the store's own typical sales rate, rainfall, promotion flag and holiday flag. No human has judged causation anywhere in the pipeline.

That makes Task A a test of **rule reconstruction**, not of causal reasoning, and it is not neutral between the conditions being compared:

| Condition | What it is fitted on | Task A acc@1 |
|---|---|---:|
| **EXP-04** | the rule's quantities at **the rule's own thresholds** | **100.00%** |
| **EXP-03** | the rule's quantities at **quantiles learned from data** | **91.00%** |
| EXP-02 | retrieved similar cases | 75.67% |
| **EXP-06** | causal graph + model selection | 79.00% |

EXP-04 is registered as a **diagnostic, not a baseline**, because 100% is arithmetic: given the rule's inputs at the rule's boundaries, recovering the rule is not a finding. EXP-03 is the same estimator with learned boundaries — a legitimate baseline, but on the same continuum, and its 12-point lead over EXP-06 has to be read in that light.

This was predicted before EXP-06 was built:

> *"Graph nodes carry derived quantities → Task A becomes tautological; only Task B and faithfulness carry meaning."*
> — EXP-04 report §7.4

**No further modelling resolves this.** It is resolved only by obtaining labels the rule did not generate and asking whether the ranking survives. That is what this protocol does.

---

## 2. What the study will answer

1. **Is the derived rule a reasonable proxy for human judgement?** Agreement between the rule and the adjudicated human label gives the ceiling any method can reach on derived labels.
2. **Does EXP-03's 12-point Task A lead survive?** If it narrows under human labels, part of that lead was rule recovery. If it holds, it is a genuine deficit and the thesis must report it as one.
3. **Which classes are genuinely ambiguous to a human?** `DEMAND_SURGE_UNEXPLAINED` is a residual category — "sold fast, no driver found" — and is the class every condition struggles with. If humans also disagree on it, the ceiling there is low for everyone and the metric should be interpreted accordingly.

The protocol does not presuppose an answer to any of these.

---

## 3. Design

### Sample

**50 cases**, stratified proportionally by derived label, drawn only from the **first 100 cases by `annotation_order`** — the same cases every condition was evaluated on. Annotating unevaluated cases would produce a reference set that cannot be compared with anything already measured.

| Class | Cases |
|---|---:|
| DEMAND_SURGE_WEATHER | 11 |
| REPLENISHMENT_FAILURE | 10 |
| DEMAND_SURGE_UNEXPLAINED | 9 |
| DEMAND_SURGE_PROMO | 8 |
| CHRONIC_UNDERSTOCK | 6 |
| LATE_REPLENISHMENT | 6 |

Stratification is by **derived label**, not by sampling stratum, because the question is whether the per-class picture changes. `FEEDBACK_LOOP` is a stratum rather than a label and is not used.

### What the annotator sees

Exactly what EXP-01 was given: the raw hourly record, day totals, weather and promotion flags, and the store's own typical figures. One plain-text file per case.

### What is withheld, and why

`rate_z`, `precpt_z`, `oos_freq_7d`, `prev_rate_z`, `is_disruption`, `is_feedback`, `own_mean_rate`, `own_p90_oos`, `derived_label`, `stratum`, `hops`.

These are the rule's inputs or its output. Showing any of them would import the rule into the annotation and defeat the entire purpose — the annotator would be reconstructing the rule rather than judging the case. **This is enforced by an assertion in `build_annotation_set.py`, not by care**: the builder raises if any forbidden field name appears in a rendered evidence file.

### Blinding

The sheet carries **no model predictions and no derived label**. The answer key is written to a separate file (`*_key.parquet`) that must not be opened until both annotators have finished, or the agreement figure is worthless.

---

## 4. Procedure

### Step 1 — Pilot (D-009 requirement)

```bash
python -m src.annotation.build_annotation_set --pilot     # 10 cases
```

Both annotators label the same 10 cases independently. Then:

```bash
python -m src.annotation.score_annotation --pilot
```

**Gate:** Cohen's kappa ≥ 0.60 (substantial). Below that, revise the instrument — usually the label definitions — and repeat the pilot on 10 fresh cases. Two hours here protects the full annotation.

### Step 2 — Full annotation

```bash
python -m src.annotation.build_annotation_set --n 50
```

Both annotators complete `annotation_set.csv` independently, filling:

| Column | What goes in it |
|---|---|
| `annotator_N_label` | one of the seven permitted labels |
| `annotator_N_confidence` | high / medium / low |
| `annotator_N_chain` | optional: the causal steps, `A -> B -> C` |

Permitted labels: `REPLENISHMENT_FAILURE`, `LATE_REPLENISHMENT`, `CHRONIC_UNDERSTOCK`, `DEMAND_SURGE_WEATHER`, `DEMAND_SURGE_PROMO`, `DEMAND_SURGE_UNEXPLAINED`, `AMBIGUOUS`.

`AMBIGUOUS` is a permitted answer and should be used rather than guessed at. A case both annotators call ambiguous is itself a finding about the benchmark's ceiling.

### Step 3 — Adjudication

Disagreements are resolved by discussion and recorded in `adjudicated_label`. The pre-adjudication labels are **kept**, because kappa must be computed on independent judgements, not on the resolved ones.

### Step 4 — Re-score

```bash
python -m src.annotation.score_annotation
```

Re-scores every condition against the adjudicated labels on the same 50 cases and reports the EXP-06 − EXP-03 gap on derived labels versus human labels.

---

## 5. How to report the outcome

Both directions must be pre-committed, so that whichever occurs is reported as a result rather than as a surprise.

| If the EXP-03 lead… | Then |
|---|---|
| **narrows or reverses** | Part of EXP-03's Task A advantage was rule recovery. Report the derived-label figure *and* the human-label figure side by side; the derived-label ranking is then known to be biased and must not be quoted alone. |
| **holds** | EXP-03's advantage is real and not an artefact. Report it plainly as a deficit of the proposed framework, and rest the contribution on Task B and faithfulness (which EXP-03 cannot do at all: hop completeness 0.050). |

**In both cases the derived-label results stay in the thesis.** They are not replaced — 50 cases cannot replace 100, and the human set is a validity check on the larger one, not a substitute for it.

---

## 6. Limitations to state

- **n = 50.** Enough to see a 12-point gap move substantially; not enough to resolve a small difference. Significance must be computed (`src.evaluation.compare` on the re-scored labels), never inferred from the point estimate.
- **Two annotators, one of whom is the supervisor** (D-009). This removes the ethics lead time but means the annotators are not independent of the study's framing.
- **The annotators see the same evidence as EXP-01**, which is deliberately less than EXP-02 or EXP-06 receive. The human labels are therefore a judgement on the raw record, which is the right reference for *what the record supports* — but it is not a ceiling on what a method with retrieval could justify.
- **Derived labels remain the primary reference** for the 100-case results. This study qualifies them; it does not replace them.

---

## 7. Artefacts

| Path | Contents |
|---|---|
| `data/annotation/annotation_set.csv` | blank sheet, 50 cases, both annotators |
| `data/annotation/annotation_cases/` | 50 evidence files, one per case |
| `data/annotation/annotation_set_key.parquet` | derived labels — **do not open until annotation is complete** |
| `data/annotation/pilot_set.csv` | 10-case pilot sheet |
| `data/annotation/pilot_cases/` | 10 pilot evidence files |
| `src/annotation/build_annotation_set.py` | builder, with the leakage assertion |
| `src/annotation/score_annotation.py` | kappa, rule–human agreement, ranking re-score |
