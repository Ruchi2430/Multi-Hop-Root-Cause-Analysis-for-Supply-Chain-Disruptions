# Design Decisions — Your Three Questions, Answered

## Multi-Hop Root Cause Analysis for Supply Chain Disruptions

**What this is:** plain-language answers to three questions you raised, with worked examples so you can see exactly what I mean rather than just take my word for it.

---

## Table of Contents

1. [Do you really need all three datasets?](#question-1--do-you-really-need-all-three-datasets)
2. [If only one — which one, and why?](#question-2--if-only-one-which-one-and-why)
3. [What's wrong with the current plan?](#question-3a--whats-wrong-with-the-current-plan)
4. [What would make the thesis more novel?](#question-3b--what-would-make-the-thesis-more-novel)
5. [Final recommendation](#final-recommendation)

---

# Question 1 — Do you really need all three datasets?

## Short answer

**No. One dataset is enough for a strong master's thesis. Using all three is a genuine risk to finishing on time.**

Let me explain why, because the reason is not the one most people expect.

## The reason is not "too much data"

Loading 4.5 million rows is easy. Your laptop did it in under a minute. Data volume is not the problem.

The problem is that **each dataset multiplies the slow, human work** — and the slow work is what kills projects like this.

Here is what each dataset costs you:

| Work item | Time per dataset | Can you reuse it for the next dataset? |
|---|---|---|
| Loading and cleaning | ~2 days | ✗ No — different columns entirely |
| Working out what "normal" looks like | ~1 day | ✗ No — different entities |
| Writing root-cause rules | ~3 days | ✗ No — completely different logic |
| Writing the ontology (allowed cause→effect links) | ~2 days | ✗ No |
| **Human annotation of the answer key** | **~3–4 weeks** | **✗ No** |
| Building the retrieval engine | — | ✓ Yes, write once |
| Building the GenAI layer | — | ✓ Yes, write once |
| Building the evaluation harness | — | ✓ Yes, write once |

Look at the bottom half. The **engine** is written once and reused. That part is cheap.

Look at the top half. Everything above the line has to be redone from scratch for each dataset. And one line dominates everything else.

## The real bottleneck: human annotation

To prove your system works, you need an answer key that a human produced independently — not one your own rules produced. That's the gold set.

- **One dataset:** 150 cases to annotate
- **Three datasets:** 450–600 cases to annotate

### A worked example of why that matters

Say you and one classmate annotate together. Realistically, one case takes about 8 minutes: read the dossier, look at the hourly sales pattern, compare to the store's normal week, decide the cause, write down the chain.

| | One dataset | Three datasets |
|---|---|---|
| Cases | 150 | 450 |
| × 2 annotators (independent) | 300 annotations | 900 annotations |
| × 8 minutes each | 40 hours | **120 hours** |
| Plus adjudicating disagreements | ~6 hours | ~18 hours |
| **Total human time** | **~46 hours** | **~138 hours** |

Forty-six hours spread over four weeks is doable alongside coding. A hundred and thirty-eight hours is a full month of nothing else — and you do not have a spare month.

And that assumes nobody drops out, nobody gets sick, and your annotation instrument works perfectly on the first try. It won't.

## So what should you actually do?

Not all-or-nothing. **Tier them by how much they cost versus what they give you:**

| Layer | What it's for | How deeply you evaluate it | Cost | My verdict |
|---|---|---|---|---|
| **L3 FreshRetailNet** | Your main study | Everything — gold set, all experiments, all ablations | ~6 weeks | **Essential** |
| **L1 Supplier network** | Showing it generalises | Ground truth is **computed free** — no annotation at all | **~3 days** | **Keep — best value in the project** |
| **L2 LaDe delivery** | Showing it generalises | Rule-based labels only, no gold set | ~1 week | **Optional — cut this first** |

### Why L1 is almost free

This surprised me when I checked your data, and it's worth understanding.

The supplier network has **no timestamps and no disruption events**. At first glance that looks like a fatal flaw. But it means the ground truth doesn't need a human at all — **you compute it**.

Here's the worked example:

```
Your real network:  Vallourec SACA → Sonatrach Group → (3 more firms) → Final customer

Step 1: You pick a firm and say "this one fails."
        → Vallourec SACA is disrupted.

Step 2: You trace downstream over the REAL network edges.
        → Sonatrach Group is affected (1 hop)
        → Three more firms affected (2 hops)
        → Final customer affected (3 hops)

Step 3: The correct answer is now known EXACTLY.
        You planted the failure, so you know the true root cause
        and the true path. No human judgement needed.

Step 4: You give the system only the symptom ("final customer disrupted")
        and check whether it recovers Vallourec and the right path.
```

The **network is completely real** — 6,495 firms, 17,341 real supplier relationships, 1,117 firms with genuine three-tier downstream reach. Only the failure event is simulated, and you say so plainly in the thesis.

Three days of work, zero annotation, and you get real multi-tier evidence. That's why it stays.

### Why L2 is the one to cut

L2 is the opposite trade. It has **real events** (actual delivery delays), which sounds better — but:

- Only **15 days** of data (18 March to 1 April)
- The sign-off coordinates are **100% empty**, so you can't measure distance travelled
- Timestamps have **no year** in them
- It needs its **own gold set** to be credible, which is the expensive thing
- And it's **last-mile delivery to consumers** — structurally *downstream* of a shop, so it can't even be a cause of a stockout

It's a week of work for the weakest evidence of the three. If you're behind schedule in Week 7, this is what goes.

## The order to cut, if you fall behind

```
1st to go:  L2's gold set     (keep L2 with rule-based labels only)
2nd to go:  L2 entirely
3rd to go:  L1 entirely
NEVER:      L3
```

Decide this at the Week 7 checkpoint, honestly. Cutting on time costs you a chapter section. Discovering in Week 9 that you can't finish costs you the thesis.

---

# Question 2 — If only one, which one and why?

## Short answer

**FreshRetailNet.** It isn't a close call.

## Eight reasons, with the evidence

### 1. It's the only one where you get the answer key for free

This is the big one.

In FreshRetailNet, **the hour a stockout starts tells you why it happened.** You don't need a human to tell you — the data tells you.

```
Store opens at 06:00 already empty
   → Nobody delivered stock overnight
   → This is a SUPPLY failure

Store has stock at 06:00, sells unusually fast, empty by 17:00
   → Customers bought more than normal
   → This is a DEMAND surge
```

And your data actually shows this split clearly:

| When the stockout started | How often | What it means |
|---|---|---|
| **06:00 — opening time** | **7.8%** | Supply failed overnight |
| 10:00–15:00 | 38.7% | Ran down through the day |
| **16:00–18:00** | **28.5%** | Evening rush cleaned it out |

Two clear peaks. Two different causes. **Separable for free, on millions of rows.**

In LaDe you'd have to invent a definition of "late" and then hand-label causes. In the supplier network there are no events to label at all.

### 2. It answers the exact question your topic proposal asks

Your submitted proposal says this:

> *"a stockout may not be caused only by high demand; it may also be linked to a supplier delay, late shipment, low warehouse inventory, or an earlier planning decision."*

Every single one of those four is visible in this dataset:

| Your proposal says | In the data it is | How you detect it |
|---|---|---|
| "high demand" | Demand surge | Selling faster than this store normally does |
| "supplier delay / late shipment" | Replenishment failure | Opens at 06:00 already empty |
| "low warehouse inventory" | Chronic under-stocking | Runs out most days, no unusual selling |
| "an earlier planning decision" | Understated forecast | Yesterday's stockout hid real demand, so today's order was too small |

**You don't need three datasets to answer your own research question.** It's all in one.

### 3. Hourly detail makes "causal" defensible

This is subtle but important for your viva.

To claim A caused B, you must show A happened *before* B. With daily data you often can't — both happened "on Tuesday."

FreshRetailNet gives you **24 hourly values per row**. So you can say:

```
09:00  Rain starts          ← cause
10:00  Sales rate jumps     ← 1 hour later
13:00  Shelf goes empty     ← 3 hours after that
```

That ordering is exact. An examiner asking *"how do you know the rain didn't follow the stockout?"* gets a precise answer. With LaDe's 15 days and daily aggregates, you'd be waving your hands.

### 4. Ninety days instead of fifteen

| | FreshRetailNet | LaDe |
|---|---|---|
| Days of data | **90** | 15 |
| Day-of-week patterns | ✓ Yes, ~13 of each weekday | ✗ Barely 2 of each |
| Statistical lag testing | ✓ Up to 7 days | ✗ 3 days at most, and shaky |

With 15 days you can't even reliably say "Mondays are different from Fridays."

### 5. It contains a genuinely deep chain

Here's the strongest single finding available to you — and it's six hops long, all real:

```
Heavy rain on Monday
  ↓
Customers buy more vegetables than usual
  ↓
Shelf empties by 3pm instead of 9pm
  ↓
Six hours of stockout
  ↓
Recorded sales look LOW (nobody could buy what wasn't there)
  ↓
Tuesday's replenishment order is calculated from that low number — too small
  ↓
Tuesday morning the store opens empty again
```

That last step is a **feedback loop**: the stockout hides the true demand, which causes the next stockout. It's the reason FreshRetailNet was published in the first place (it's a "censored demand" dataset), and **nobody has treated recovering it as a root-cause-analysis problem.**

That's your headline result, and it exists in no other dataset you have.

### 6. The symptom is directly recorded, not guessed

`hours_stock_status` literally says, hour by hour, whether the product was available. You're not inferring the problem — it's written down.

In LaDe you'd have to decide: is 200 minutes late? 300? It's a judgement call, and every judgement call is something an examiner can question.

### 7. The possible causes are in the same file

Weather, promotions, discounts, holidays — all sitting right there as columns, on the same rows. You don't have to join anything or find external data.

### 8. Enough data to be statistically confident

4.5 million rows, 18 cities, 898 stores, 865 products. If you need 2,000 cases of a rare cause type, you'll find them.

## The bonus reason that changes everything

Here's something worth pausing on.

The main argument for keeping three datasets is *"I need to show my framework generalises — that it's not locked to one domain."* That's RQ4, and it's what answers the criticism in your own literature review.

**But FreshRetailNet has 18 cities.**

So you can do this:

```
Build the causal graph using cities 1-12 only.
Then test it on cities 13-18, which it has never seen.

Does a causal structure learned in Shanghai still work in Beijing?
```

That is a **real generalisation test**, it uses data the system has genuinely never seen, and it costs you about **one day**.

You get your RQ4 evidence without a second dataset and without a single extra annotation.

---

# Question 3a — What's wrong with the current plan?

I went back through my own documents critically. Here's what I found, most serious first.

## Issue 1 — There's no "dumb baseline" to beat 🔴 Critical

**The problem:** I gave you four baselines but forgot the most basic one — always guessing the most common answer.

**Why this is serious.** Imagine your results say:

> *"Our system identified the correct root cause 42% of the time."*

Sounds reasonable. But now suppose 40% of all your cases are `DEMAND_SURGE_UNEXPLAINED`. A system that ignores all the data and **always** says "demand surge, don't know why" would score 40%.

Your sophisticated GenAI framework beat a coin-flip-level guess by **two percentage points**.

Without that comparison in the table, nobody — including you — can tell whether 42% is good or embarrassing.

**The fix:** add **EXP-00: Majority Class**. It takes ten minutes to write:

```python
# The dumbest possible system. Every method must beat this.
prediction = most_common_label_in_training_set
```

Report it as the **floor** in every results table. This is standard practice and its absence would be noticed immediately.

---

## Issue 2 — The onset-hour rule rested on an unchecked assumption ✅ RESOLVED 25 Sep 2026

**The problem:** My whole ground-truth scheme says *"opens at 06:00 empty = supply failure."*

That's only true **if stores are restocked overnight and never during the day.**

**A worked example of how this breaks:**

```
Suppose the store actually gets deliveries twice a day — 05:00 and 14:00.

Now look at this row:
  06:00  empty     ← my rule says "SUPPLY FAILURE"
  07:00  empty
  ...
  14:00  restocked
  15:00  has stock

But the real story might be: the morning delivery was fine, they just
sold out completely yesterday evening and the shelf sat empty for a
few hours until the afternoon truck. That's not a supply failure at
all — it's normal operation with a gap.
```

If that pattern is common, my label is wrong and every number downstream is built on sand.

**The fix — do this in Week 1, before anything else:**

```python
# Look for stock coming BACK during the day.
# If status goes 1 -> 0 mid-day, that's a mid-day restock.
restocks = ((stock[:-1] == 1) & (stock[1:] == 0)).sum(axis=1)
print("Rows with a mid-day restock:", (restocks > 0).mean())
```

### ✅ RESULT — checked on all 4,500,000 rows

| Measure | Value |
|---|---|
| Stockout rows where stock returns mid-day | **13.86%** (282,728) |
| Rows that **open** stocked out | 280,921 |
| → restocked later that day | **35.29%** (100,345) |
| → stay empty all day | **64.71%** (180,576) |

**The assumption was wrong, and correcting it improved the taxonomy.** Over a third of stores opening without stock are restocked during the day — that is a *late* delivery, not a *missing* one, and a planner would act differently on each.

The single class was therefore split:

- `REPLENISHMENT_FAILURE` — opens empty, stays empty → delivery never arrived
- `LATE_REPLENISHMENT` — opens empty, restocked later → delivery arrived late

This is reported in the thesis as a validated correction, not hidden. Testing your own assumption and finding it partly wrong is a stronger result than assuming it held.

---

## Issue 3 — I called it "causal" when it's really "associated" 🟠 Serious

**The problem:** Section 6 of the build plan says you measure "conditional lift" and then calls the result a causal graph.

Lift measures *"when A happens, does B happen more often?"* That's **correlation**, even with careful controls.

**A worked example of the difference:**

```
You find: when it rains, stockouts go up 3x.   ← this is lift, it's association

But maybe:
  - Rain days are also weekends (more shoppers)
  - Rain days have more promotions (retailers push umbrellas, soup, etc.)
  - Rain delays the delivery truck, not the customers

"Rain causes stockouts" might be completely wrong.
It could be "weekends cause stockouts" and rain just happens on weekends.
```

**The fix — you don't need do-calculus for a master's thesis. You need honesty.** Add one short subsection:

> *"Edge weights are estimated using conditional lift stratified by city, day-of-week and product category. This adjusts for those three confounders. It assumes no unmeasured confounding — an assumption that cannot be verified with observational data. Where possible, edges are additionally supported by temporal precedence and Granger testing. Edges should therefore be read as 'statistically supported causal candidates' rather than established causal facts."*

That paragraph converts a weakness into evidence that you understand your own method. Examiners reward this.

---

## Issue 4 — Your GenAI layer might add nothing, and I flagged it but didn't solve it 🟠 Serious

**The problem:** Look carefully at what each does:

| EXP-04 (no GenAI) | EXP-05 (with GenAI) |
|---|---|
| Walk the graph backwards | Walk the graph backwards |
| Pick the highest-weight path | Give candidate paths to the LLM |
| Output that path | LLM picks one |

If the LLM mostly picks the highest-weight path anyway... **the two systems produce the same answer** and your GenAI contribution measures zero.

**A worked example of the risk:**

```
Candidate paths retrieved for one stockout:

  Path A:  weight 0.81   Rain → Demand surge → Early depletion → Stockout
  Path B:  weight 0.77   Promo → Demand surge → Early depletion → Stockout
  Path C:  weight 0.34   Chronic understock → Stockout

EXP-04 picks A (highest weight). Done.
EXP-05 asks the LLM... which reads the evidence and also picks A.

Same answer. GenAI contributed nothing measurable.
```

**The fix — give the LLM jobs that graph-walking genuinely cannot do**, then test those specifically:

| Job the LLM does | Why traversal can't | How you measure it |
|---|---|---|
| **Break near-ties using context** | 0.81 vs 0.77 is a coin flip to a traversal algorithm. The LLM can read that the promo ended two days ago and rule out Path B | Accuracy on cases where top-2 weights are within 0.1 |
| **Reject business-nonsense paths** | Traversal will happily output a statistically strong but operationally absurd chain | Count of implausible paths rejected |
| **Say "I don't know"** | Traversal always returns its best path, however weak | Abstention precision/recall |
| **Explain it to a planner** | Traversal outputs node IDs, not sentences | Expert rating 1–5 |

Now if EXP-05 ties EXP-04 on raw accuracy but wins on ties, abstention and explanation quality, **you still have a real finding.** You've shown GenAI adds judgement and communication, not raw accuracy — which is an honest and interesting conclusion.

---

## Issue 5 — Rare causes will be hidden by plain accuracy 🟠 Serious

**The problem:** Supply failures are only **7.8%** of stockouts. Plain accuracy lets a system ignore them entirely and still look good.

**A worked example:**

```
100 test cases:
    8 are SUPPLY FAILURE
   92 are DEMAND-related

Your system gets every single demand case right and every supply case wrong.

Plain accuracy = 92%.   Looks excellent!
Reality = it completely fails at the most operationally important category,
          because a supply failure is the one a planner can actually act on.
```

**The fix:** report **macro-F1** (which averages per-class, giving rare classes equal weight) alongside accuracy, plus a full per-class table:

| Root cause | n | Precision | Recall | F1 |
|---|---|---|---|---|
| REPLENISHMENT_FAILURE | 30 | | | |
| DEMAND_SURGE_WEATHER | 30 | | | |
| DEMAND_SURGE_PROMO | 30 | | | |
| DEMAND_SURGE_UNEXPLAINED | 30 | | | |
| CHRONIC_UNDERSTOCK | 30 | | | |
| **Macro average** | | | | |

---

## Issue 6 — I asked for a calibration metric your sample can't support 🟡 Moderate

**The problem:** I put ECE (calibration error) on a 150-case gold set. ECE works by bucketing predictions by confidence — typically into 10 buckets.

```
150 cases ÷ 10 confidence buckets = 15 cases per bucket

One case changing its answer moves that bucket by 6.7 percentage points.
The number would be pure noise.
```

**The fix:** compute ECE on the **silver set (2,000 cases)** where you have enough per bucket. Report gold ECE as indicative only, with the small sample stated.

---

## Issue 7 — Per-class results on 150 cases are thin 🟡 Moderate

150 cases ÷ 5 classes = **30 per class**. Confidence intervals at n=30 are wide enough to overlap almost everything.

**The fix — pick one:**
- Raise the gold set to 250 (50 per class), **or**
- Report per-class numbers as *descriptive only*, and do all significance testing on the overall score, saying so explicitly.

Either is fine. Pretending n=30 supports strong per-class claims is not.

---

## Issue 8 — "Statistical only" baseline isn't specific enough to code 🟡 Moderate

I wrote "highest-lift predictor or decision tree" — that's two different things and neither is a specification.

**The fix — pick one and define it exactly:**

> **EXP-03:** For the symptom node, return the single incoming edge with the highest conditional lift, and report its source as the root cause. Single hop only, no LLM, no path.

Now it's unambiguous and someone else could reproduce it.

---

## Issue 9 — Your headline chain might be too rare to evaluate 🟡 Moderate

The six-hop feedback loop is your best story. But **I never checked how many instances exist.**

If there are only 150 across the whole dataset, you can't build a gold set from it and it can't carry a chapter.

**✅ RESOLVED — counted on the full dataset:**

```python
feedback_cases = df[
    (df.prev_oos_hours >= 4) &      # yesterday genuinely ran out
    (df.prev_rate_z > 1.5) &        # demand was suppressed, not just low
    (df.onset_hour == 6) &          # today opens empty
    (df.is_disruption)
]
print("Feedback loop cases:", len(feedback_cases))
```

### ✅ RESULT

| Measure | Value |
|---|---|
| **Feedback-loop cases** | **11,303** |
| Distinct store-product series | 9,176 |
| Stores covered | 877 of 898 |
| Cities covered | **18 of 18** |
| Mean stockout duration | **15.29 hours** |
| Mean prior-day demand surge | z = 2.56 |

Well above the 2,000 threshold, and spanning every city — so it survives the spatial hold-out. **Build the headline result on this.**

---

## Issue 10 — Comparing speed between local and API models is unfair 🟡 Moderate

```
Local model:  3.2 seconds  ← just computation
API model:    4.1 seconds  ← computation + internet round trip + queuing
```

That comparison says nothing useful about the models.

**The fix:** report **tokens used** as the main efficiency measure (hardware-independent, directly comparable), with wall-clock time as secondary and clearly labelled as including network latency.

---

## Issue 11 — Annotation has no pilot round 🟡 Moderate

If you annotate 150 cases and *then* discover your two annotators agreed only 45% of the time, you've lost four weeks and you cannot recover them.

**The fix:** run a **10-case pilot in Week 3**. Both annotators do the same 10, compare, and if agreement is poor, fix the instructions before scaling. Two hours in Week 3 protects four weeks of work.

---

## Issue 12 — The Week 2 ground-truth deadline is the likeliest thing to slip 🟡 Moderate

Everything downstream depends on ground truth existing by end of Week 2. It's the tightest point in the whole plan.

**The fix:** start drafting the labelling rules in **Week 1**, in parallel with data loading. They're mostly independent — you can write and test the rule logic on a 10,000-row sample while the full ingest runs.

---

## Issues at a glance

| # | Issue | Severity | Fix cost |
|---|---|---|---|
| 1 | ~~No majority-class baseline~~ | ✅ **RESOLVED** | Floor measured at 26.64% |
| 2 | ~~Onset-hour assumption unchecked~~ | ✅ **RESOLVED** | Checked; class split into two |
| 3 | "Causal" overclaimed | 🟠 Serious | 1 paragraph |
| 4 | GenAI may add nothing | 🟠 Serious | Redesign what you measure |
| 5 | Rare classes hidden by accuracy | 🟠 Serious | Add macro-F1 |
| 6 | ECE on too-small sample | 🟡 Moderate | Move to silver set |
| 7 | 30 cases per class is thin | 🟡 Moderate | Raise n or soften claims |
| 8 | EXP-03 underspecified | 🟡 Moderate | Write one sentence |
| 9 | ~~Feedback-loop count unknown~~ | ✅ **RESOLVED** | 11,303 cases confirmed |
| 10 | Unfair speed comparison | 🟡 Moderate | Report tokens instead |
| 11 | No annotation pilot | 🟡 Moderate | 2 hours in Week 3 |
| 12 | Week 2 deadline too tight | 🟡 Moderate | Start rules in Week 1 |

**Issues 1, 2 and 9 were resolved on 25 September 2026.** The foundation is confirmed: the onset signal is real but needed a two-way split, the feedback loop has 11,303 instances, and the majority-class floor is 26.64%. Issues 3–8 and 10–12 remain open.

---

# Question 3b — What would make the thesis more novel?

## What's already novel

These are genuinely new and you should claim them clearly:

| # | What it is | Why it's new |
|---|---|---|
| 1 | **Deriving root-cause labels from stockout onset time** | There's no public benchmark for multi-hop supply chain root cause analysis. Everyone hand-labels or uses simulated data. Getting thousands of real labels from the arithmetic of *when* a stockout started is genuinely new |
| 2 | **Treating the censored-demand loop as an RCA problem** | People study censored demand for *forecasting*. Nobody has framed "stockout hides demand → bad forecast → next stockout" as a chain to be traced and explained |
| 3 | **Measuring how often the GenAI invents evidence** | Supply chain GenAI papers overwhelmingly report accuracy and stop. Making every claim cite an edge ID, so fabrication is automatically detectable, is rare |
| 4 | **Letting the system say "I don't know"** | Almost nobody reports abstention. You get it nearly free because your `AMBIGUOUS` cases already exist |

## What I'd add — two cheap, high-value additions

### Addition 1 — Test on cities the system has never seen ⭐

**One day of work.**

You have 18 cities. Build the causal graph on 12 of them. Test on the other 6.

```
TRAINING:  cities 1-12   → learn which causes lead to which effects
TESTING:   cities 13-18  → the system has never seen these stores

Question: does a causal structure learned in one set of cities
          still work in different cities?
```

**Example of what you'd report:**

| Test set | acc@1 | Path F1 |
|---|---|---|
| Same cities (seen) | 0.68 | 0.71 |
| **New cities (unseen)** | **0.61** | **0.64** |
| Drop | −0.07 | −0.07 |

> *"Performance dropped 7 points on unseen cities, indicating the learned causal structure is largely transferable but partly city-specific."*

That's a real, interesting, quotable result. And notice — **it answers RQ4 (generalisation) without needing a second dataset at all.**

### Addition 2 — Test on time the system has never seen ⭐

**One day of work.**

```
TRAINING:  days 1-60    (late March to late May)
TESTING:   days 61-90   (late May to late June)
```

**Why this is genuinely interesting:** nobody in this literature asks whether causal structure is *stable over time*. If the graph learned in spring stops working in summer, that's an important practical finding — it means these systems need retraining, and you'd be the one who showed it.

**Example of what you'd report:**

> *"Accuracy fell from 0.68 to 0.59 when testing on a later time period, suggesting causal edge weights drift and would require periodic re-estimation in deployment."*

That sentence is worth a paragraph in your discussion chapter and possibly a line in your abstract.

### Both together

Two days of work, and you can write:

> *"The framework was evaluated under three conditions: standard hold-out, spatial hold-out (unseen cities), and temporal hold-out (unseen time period)."*

That sounds like a properly designed study, because it is one.

---

## Addition 3 — Replace SHAP/LIME with something that actually applies

**Two days.**

Your proposal promises SHAP and LIME for explainability. **They don't apply to your system.** They explain which *input features* drove a prediction from a machine learning model. You don't have one — you have a graph and a language model.

Use **counterfactual path ablation** instead. It's simpler and it fits:

```
1. System says: Rain → Demand surge → Early depletion → Stockout

2. Now delete the "Rain → Demand surge" edge from the graph.

3. Re-run the same case.

4a. If the answer changes → that edge genuinely mattered.
4b. If the answer is the same → that edge was decorative.
```

**Example of what you'd report:**

| Edge removed | Diagnosis changed? | Importance |
|---|---|---|
| Rain → Demand surge | Yes → became "Promo" | **High** |
| Demand surge → Early depletion | Yes → abstained | **High** |
| Early depletion → Stockout | No | Low |

This is a real explainability method, it's honest about your architecture, and a reviewer who knows XAI will notice you chose correctly.

---

## Two more, if you have time

| Addition | What it gives you | Example output |
|---|---|---|
| **Cost-weighted scoring** | A missed supply failure costs more than a mislabelled demand surge. Weight errors by business impact | *"Business-weighted error was 23% lower than the best baseline, despite only a 4-point accuracy gain"* |
| **Confidence-coverage curve** | What a planner actually needs to know before trusting it | *"At 80% confidence threshold, the system covers 60% of cases at 91% accuracy, referring the rest to a human"* |

That second one is what makes a thesis feel like it was written by someone who thought about real use.

## Two things to leave out

| Skip this | Why |
|---|---|
| **Multi-agent / Agentic AI** | Your proposal mentions it, but it has no research question and no metric attached. It's a lot of engineering that you cannot evaluate, and unevaluated components get marked down. Move it to future work |
| **Corrective action generation** | Same problem. "The system suggests what to do" sounds good until an examiner asks *"and how did you measure whether the suggestions were any good?"* |

---

## Novelty additions summary

| # | Addition | Days | Priority | What it gets you |
|---|---|---|---|---|
| 1 | Onset-hour ground truth | ✓ planned | ⭐ Core | The benchmark contribution |
| 2 | Censored-demand loop | ✓ planned | ⭐ Core | The headline result |
| 3 | Hallucination measurement | ✓ planned | ⭐ Core | The safety finding |
| 4 | Abstention | ✓ planned | ⭐ Core | Rare in this literature |
| 5 | **Spatial hold-out** | **1** | **⭐ Add** | RQ4 answered without a 2nd dataset |
| 6 | **Temporal hold-out** | **1** | **⭐ Add** | A question nobody has asked |
| 7 | **Counterfactual path ablation** | **2** | **⭐ Add** | Fixes the SHAP/LIME mistake |
| 8 | Cost-weighted scoring | 1 | If time | Business relevance |
| 9 | Confidence-coverage curve | 1 | If time | Deployment realism |
| 10 | Agentic AI | many | **Skip** | No RQ, no metric |
| 11 | Corrective actions | many | **Skip** | No RQ, no metric |

---

# Final Recommendation

## What to do

**Use FreshRetailNet as your main dataset.** Add the supplier network late and cheaply (three days, no annotation). Keep LaDe only if you're ahead of schedule in Week 7.

**Add the two hold-out experiments.** Spatial and temporal. Two days total, and they give you genuine generalisation evidence from a single dataset.

**Fix the three critical issues this week:**
1. Add the majority-class baseline — ten minutes
2. Check whether mid-day restocking happens — one hour
3. Count how many feedback-loop cases exist — twenty minutes

## What to tell your supervisor

> *"I'm focusing the implementation on FreshRetailNet because it's the only one of the three where root-cause labels can be derived directly from the data rather than hand-annotated, which means I can build a proper benchmark within the timeframe. I'll demonstrate generalisation three ways: unseen cities, an unseen time period, and the supplier network — which costs almost nothing because its ground truth is computed from real network topology. The LaDe delivery data stays in scope as a secondary demonstration if time allows, and I'll report honestly if it doesn't."*

That is a defensible, well-reasoned scope decision — not a retreat. Supervisors respond well to a student who can explain *why* they narrowed scope.

## The one sentence to remember

**Depth beats breadth in a master's thesis.** One dataset, properly labelled, rigorously evaluated, with honest limitations, will score better than three datasets skimmed. Every time.
