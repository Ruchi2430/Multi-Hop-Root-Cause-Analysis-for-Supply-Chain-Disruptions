# ABL-01 — Single-Hop Ablation `max_hops = 1`

**Role:** The decisive test of the thesis premise — is multi-hop traversal actually required?
**Status:** Complete · 100 cases × 3 seeds (42, 43, 44) · 0 errors · $0.0970
**Config:** `config/experiments/abl_01.yaml` · config stamp `9cf9cd75fd9f`
**Model:** `openai/gpt-oss-20b` via Groq, temperature 0.0, seed passed per call
**Verdict:** **Premise confirmed.** Removing multi-hop costs **−40.33 pp** on Task A and collapses chain reconstruction to zero exact matches.

---

## 1. Purpose

Every claim in this thesis rests on the assumption that root cause attribution in this domain **requires following a causal chain of several steps**. If a single hop backwards from the symptom did as well, the graph would be an expensive way to do something simple, and the contribution would evaporate.

The experimental design names this the decisive ablation:

> *"ABL-01 is the most important experiment in the thesis after EXP-05. If single-hop performs as well as five-hop, your central premise is wrong and you need to know in Week 7, not at viva."*
> — `docs/EXPERIMENTAL_DESIGN.md`

It became more important still after EXP-06 was scored. EXP-06 **loses Task A to the statistical baseline** by 12 points (EXP-06 §9.3), so the contribution now rests entirely on multi-hop chain quality. ABL-01 is what validates or refutes that.

---

## 2. Design

A **single-variable ablation**. `abl_01.yaml` is byte-identical to `exp_06.yaml` except:

```diff
- max_hops: 5
+ max_hops: 1
```

Same graph, same edge weights, same ontology filter, same temporal filter, same beam width, same fan-out cap, same abstention rule, same near-tie threshold, same prompt, same model, same seeds, same 100 cases. Any difference is attributable to search depth and nothing else.

---

## 3. Results

All figures over three seeds, 100 cases each, 0 errors.

### Task A — root cause localisation

| Metric | seed 42 | seed 43 | seed 44 | **mean** | sd | **EXP-06** | Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Accuracy at rank 1 | 39.00% | 40.00% | 37.00% | **38.67%** | 1.53 | 79.00% | **−40.33** |
| Accuracy at rank 3 | 71.00% | 69.00% | 71.00% | **70.33%** | 1.16 | 93.00% | −22.67 |
| Macro F1 | 0.368 | 0.388 | 0.352 | **0.369** | 0.018 | 0.793 | −0.424 |

### Task B — chain reconstruction (n = 64)

| Metric | seed 42 | seed 43 | seed 44 | **mean** | sd | **EXP-06** | Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Path precision | 0.828 | 0.812 | 0.820 | 0.820 | 0.008 | 0.869 | −0.049 |
| Path recall | 0.452 | 0.443 | 0.447 | **0.447** | 0.005 | 0.791 | **−0.344** |
| Path F1 | 0.581 | 0.570 | 0.575 | **0.575** | 0.006 | 0.819 | −0.244 |
| **Exact match** | 0.00% | 0.00% | 0.00% | **0.00%** | **0.00** | 40.10% | **−40.10** |
| Directional accuracy | 0.734 | 0.703 | 0.719 | **0.719** | 0.016 | 0.901 | −0.182 |
| **Hop completeness** | 0.263 | 0.255 | 0.262 | **0.260** | 0.005 | 0.726 | **−0.466** |

**Exact match is 0.00% in all three seeds.** A one-hop path cannot match a gold chain of two or more hops, and 75 of the 100 cases have `hops ≥ 2`. Path *precision* stays high at 0.820 because the one edge it does produce is usually correct — it is recall that collapses, from 0.791 to 0.447. The condition is not wrong so much as **truncated**.

### Paired comparisons

| Comparison | seed 42 | seed 43 | seed 44 | mean Δ | Holm verdict |
|---|---|---|---|---:|---|
| **vs EXP-06** (`max_hops = 5`) | −40.00 pp, p=3.26e-09 | −39.00, p=1.21e-07 | −42.00, 4F/46B, p=4.46e-10 | **−40.33** | ✅ significant in all 3 |
| **vs EXP-05** (traversal only) | −26.00 pp, p=0.000156 | −25.00, p=0.000346 | −28.00, 10F/38B, p=6.17e-05 | **−26.33** | ✅ significant in all 3 |

Against EXP-06 on seed 44: **4 fixes against 46 breaks.** Restricting depth does not trade one kind of error for another; it is close to a strict loss.

ABL-01 also falls **26 points below EXP-05**, the pure max-weight traversal with no language model at all. Single-hop retrieval plus a language model is substantially worse than multi-hop retrieval without one.

### Per class — where it fails is the whole story

| Class | n | P | R | F1 | **EXP-06 F1** |
|---|---:|---:|---:|---:|---:|
| DEMAND_SURGE_UNEXPLAINED | 18 | 0.820 | 0.759 | **0.788** | 0.742 |
| DEMAND_SURGE_PROMO | 15 | 0.603 | 0.911 | 0.726 | 0.839 |
| DEMAND_SURGE_WEATHER | 22 | 0.905 | 0.273 | 0.419 | 0.747 |
| CHRONIC_UNDERSTOCK | 12 | 0.181 | 0.417 | 0.252 | 0.429 |
| **REPLENISHMENT_FAILURE** | 20 | 0.333 | **0.017** | **0.032** | **1.000** |
| **LATE_REPLENISHMENT** | 13 | 0.000 | **0.000** | **0.000** | **1.000** |

Two classes that EXP-06 gets **perfectly right** — F1 1.000, recall 1.000, sd 0.000 — drop to **0.032 and 0.000**.

### Depth bands

| Band | n | ABL-01 | EXP-06 | Δ |
|---|---:|---:|---:|---:|
| **1–2 hops** | 36 | **13.89%** | 77.78% | **−63.89** |
| 3 hops | 18 | **75.93%** | 61.11% | **+14.82** |
| 4–6 hops | 46 | 43.48% | 86.96% | −43.48 |

The shallow band collapses hardest, which is the opposite of what a naive reading predicts, and §4 explains why.

### Faithfulness and abstention

| Metric | seed 42 | seed 43 | seed 44 | **mean** | **EXP-06** |
|---|---:|---:|---:|---:|---:|
| Grounding rate | 1.000 | 1.000 | 1.000 | **1.000** | 1.000 |
| Invented nodes | 0 | 0 | 0 | **0** | 0 |
| **Abstentions** | 26 | 26 | 26 | **26** | 7 |
| Empty chains | 26 | 26 | 26 | **26** | — |
| Near-tie cases | 17 | 17 | 17 | **17** | 40 |
| ECE | 0.322 | 0.300 | 0.349 | **0.324** | 0.028 |

Abstentions, empty chains and near-tie counts are **identical in all three seeds** (26 / 26 / 17), confirming they are properties of the truncated graph rather than of the model.

Three seeds cost **553,799 tokens and $0.0970**.

---

## 4. Why it fails — the mechanism

The naive expectation is that single-hop should do *best* on shallow cases and degrade with depth. The opposite happens: the 1–2 hop band falls to 13.89% while the 3-hop band actually *rises* to 75.93%.

The cause is visible in which cases the condition abstains on. At `max_hops = 1`, only nodes with a **direct edge into the terminal** `ExtendedStockout` can be reached at all:

| True class | Cases with no path found | Share |
|---|---:|---:|
| **REPLENISHMENT_FAILURE** | 13 / 20 | **65%** |
| **CHRONIC_UNDERSTOCK** | 7 / 12 | **58%** |
| **LATE_REPLENISHMENT** | 6 / 13 | **46%** |
| DEMAND_SURGE_WEATHER | 0 / 22 | 0% |
| DEMAND_SURGE_UNEXPLAINED | 0 / 18 | 0% |
| DEMAND_SURGE_PROMO | 0 / 15 | 0% |

**Single-hop does not degrade the graph uniformly — it amputates one half of the ontology.**

The demand-side roots survive because `DemandRateSurge -> ExtendedStockout` is a direct edge (added under D-014), so a surge is reachable in one step. The supply-side roots do not: `ReplenishmentFailure` reaches the terminal only through `OpenStockout`, and `LateReplenishment` only through a mid-day restock step. Cut the search at one hop and those roots leave the reachable set entirely.

That explains every anomaly in the results at once:

- `LATE_REPLENISHMENT` F1 **0.000** — the class is not merely hard, it is *unreachable*.
- `REPLENISHMENT_FAILURE` recall **0.017** — likewise.
- The 1–2 hop band collapses because shallow cases in this gold set are dominated by supply-side failures ("opened with no stock"), which are exactly the ones amputated.
- The 3-hop band *improves* because it is dominated by `DEMAND_SURGE_UNEXPLAINED`, which is reachable directly and no longer competes against richer multi-hop alternatives that outscore it in EXP-06.
- Abstentions rise from 7 to 26 — the condition is correctly refusing to answer when no path exists, rather than guessing.

The last point matters: the abstention mechanism behaves exactly as designed under an ablation that starves it of evidence. **26 abstentions is the honest response to 26 unreachable cases**, and the grounding rate stays at 1.000 throughout. The framework degrades safely rather than fabricating.

---

## 5. Insights

### 5.1 The multi-hop premise is confirmed, decisively

−40.33 pp on Task A, 4 fixes against 46 breaks, significant in every seed after Holm correction, with exact-match falling to zero. This is not a marginal result that needs careful framing; it is the largest effect in the study.

**Multi-hop traversal is not an elaboration of the method. It is the method.**

### 5.2 The premise is confirmed for a structural reason, not a statistical one

The gain is not "deeper search finds slightly better paths". It is that **half the declared root causes cannot be reached at all in one hop**. The ontology encodes genuinely multi-step supply-side mechanisms — a delivery failure causes an opening stockout which causes an extended stockout — and a one-hop system cannot represent that, in principle, regardless of the model sitting on top of it.

This is a stronger argument than an accuracy delta, because it does not depend on the model, the prompt, or the labels. It is a property of the domain as encoded in the ontology.

### 5.3 It also settles a question EXP-06 alone could not

EXP-06 loses Task A to EXP-03 by 12 points, which invites the reading that the graph adds nothing over simpler methods. ABL-01 rules that out: within the graph framework, depth is worth 40 points. The graph is doing substantial work — it simply is not doing the *kind* of work that a rule-derived Task A label rewards (EXP-06 §8.0).

### 5.4 Degradation is safe, not silent

Under a crippling ablation the condition abstains 26 times, invents nothing, and cites no invalid edge. A system that instead guessed when starved of evidence would have produced a higher Task A score and a dishonest one. Worth reporting as evidence that the abstention and grounding mechanisms work under stress, not only in the favourable condition.

Calibration, by contrast, degrades badly — ECE 0.324 against EXP-06's 0.028. The model remains confident while being right 39% of the time. Confidence is only meaningful when the retrieval underneath it is sound.

---

## 6. Limitations

- Single ablation dimension. ABL-02 (`max_hops = 2`) and ABL-03 (`= 3`) are not yet run, so this establishes **that** depth matters, not the minimum depth required. ABL-02 is the informative next step: if two hops recovers most of the 40 points, the useful claim is "two or more", not "five".
- 100 of 200 gold cases; derived labels (see EXP-06 §8.0 and `docs/ANNOTATION_PROTOCOL.md`).
- The mechanism in §4 is a property of **this ontology**. A domain whose root causes sit one hop from the symptom would not show this effect — which is a statement about where the method applies, and belongs in the scope section.
- Provider non-determinism: 18 of 74 labelled cases differ across seeds; acc@1 spans 3 points.

---

## 7. Reproduction

```bash
for s in 42 43 44; do
  USE_TF=0 KMP_DUPLICATE_LIB_OK=TRUE \
    python -m src.runner.run_sharded --exp abl_01 --seed $s --limit 100 --keys 5
done
python -m src.evaluation.aggregate --exp abl_01 --seeds 42,43,44
python -m src.evaluation.compare   --a exp_06 --b abl_01 --seeds 42,43,44
python -m src.evaluation.compare   --a exp_05 --b abl_01 --seeds 42,43,44
```

| Artefact | Path |
|---|---|
| Merged results | `results/raw/abl_01_seed{42,43,44}.parquet` |
| Per-seed metrics | `results/metrics/abl_01_seed{42,43,44}.json` |
| Cross-seed aggregate | `results/metrics/abl_01_aggregate.json` |

---

## 8. What ABL-01 establishes

| Question | Answer |
|---|---|
| Is multi-hop traversal necessary? | **Yes** — removing it costs 40.33 pp, significant in all 3 seeds |
| Is the loss uniform across classes? | **No** — it amputates the supply-side ontology; two classes fall from F1 1.000 to 0.032 and 0.000 |
| Can single-hop reconstruct chains? | **No** — exact match 0.00% in every seed, hop completeness 0.260 vs 0.726 |
| Does single-hop beat traversal without a model? | **No** — 26.33 pp below EXP-05 |
| Does the system fail safely? | **Yes** — 26 abstentions, 0 fabrications, grounding 1.000 |
| Does calibration survive? | **No** — ECE 0.324 vs 0.028 |

**The central premise of the thesis is confirmed. Multi-hop traversal is required, and the reason is structural: at one hop, half the declared root causes are unreachable from the symptom regardless of how good the model is.**
