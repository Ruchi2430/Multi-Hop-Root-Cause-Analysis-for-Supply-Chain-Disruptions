# End-to-End Flow Plan

## Multi-Hop Root Cause Analysis for Supply Chain Disruptions

**What this document is:** the simple, high-level picture — how the coding runs from start to finish, and what insight comes out of each stage.

**Detail lives elsewhere:** `METHODOLOGY.md` (academic framing) · `BUILD_PLAN.md` (engineering detail)

---

## The One-Line Idea

> A store runs out of stock. Instead of just reporting *"stockout"*, the system traces backwards through the chain of events that caused it, and explains that chain in plain business language.

---

## The Whole Pipeline in One Picture

```
   3 RAW DATASETS
   ├── FreshRetailNet   4.5M rows   retail stockouts     [MAIN]
   ├── LaDe              472K rows  delivery delays      [REPLICATION]
   └── Supplier KG        17K rows  firm network         [MULTI-TIER]
            │
            ▼
   ①  LOAD & CLEAN          →  one common "Event" format
            │
            ▼
   ②  BASELINES             →  what is NORMAL for each store/courier/firm
            │
            ▼
   ③  FIND REAL PROBLEMS    →  separate real disruptions from routine noise
            │
            ▼
   ④  LABEL THE CAUSE       →  WHY did it happen? (the ground truth)
            │
            ▼
   ⑤  BUILD THE CHAINS      →  cause → effect → effect → symptom
            │
            ▼
   ⑥  BUILD THE GRAPH       →  Neo4j, statistically weighted edges
            │
            ▼
   ⑦  RETRIEVE PATHS        →  walk backwards from symptom to root cause
            │
            ▼
   ⑧  GenAI LAYER           →  rank · explain · say "I don't know"
            │
            ▼
   ⑨  COMPARE vs BASELINES  →  does any of this actually help?
            │
            ▼
   ⑩  TEST ON OTHER DOMAINS →  does one engine work on all three?
            │
            ▼
        RESULTS + THESIS
```

---

## Stage-by-Stage: What You Code, What You Learn

### ① Load & Clean

**Code:** `src/ingest/` — three loaders, one output format.

| Dataset | Main work |
|---|---|
| Retail | Explode the 24-hour arrays into usable features |
| Logistics | Add missing year to timestamps, drop the 100%-null columns |
| Supplier | Build the firm-to-firm network |

Everything becomes one simple `Event` record: *what happened, to whom, when, how big*.

> **Why one format?** So the same reasoning engine works on all three datasets without rewriting it. This is the key design decision in the whole project.

**Insight you get:** How much data is actually usable. Already known: 98.5% of deliveries are usable, sign-off coordinates are 100% empty and unusable, retail has zero missing dates.

---

### ② Baselines — What Is "Normal"?

**Code:** `src/baselines/` — for every store-product, courier, and station, compute its own normal behaviour, then measure how far each day deviates from it.

**Why this stage exists — the most important finding so far:**

| Measured average | Supply failure | Demand-driven | Normal day |
|---|---|---|---|
| discount | 0.911 | 0.911 | 0.916 |
| activity flag | 0.422 | 0.426 | 0.391 |
| rainfall | 3.06 | 3.22 | 3.20 |

**These are nearly identical.** Raw numbers cannot tell the causes apart.

So you never use raw values. You always use *"how unusual is this for THIS store?"* A store selling 50 units is meaningless. A store selling 50 when it normally sells 10 is a signal.

**Insight you get:** Confirmation that deviation-based features separate the causes where raw features fail. This becomes a reported finding in the thesis.

---

### ③ Find the Real Problems

**Code:** `src/labeling/symptom.py`

**The problem:** 44.3% of store-product-days have a stockout. In fresh grocery, selling out is *normal business*, not a disruption. If you call all of that a disruption, you've labelled half your data as broken and the thesis means nothing.

**The fix:** a disruption is a stockout that is unusual **for that specific store and product** — longer than its own 90th percentile, and at least 3 hours.

```
44.3% of rows  →  7.82% real disruptions  (351,739 cases)
```

*Measured on all 4.5M rows. Threshold frozen in `config/thresholds.yaml`.*

**Insight you get:** A defensible definition of "disruption". This alone fixes a flaw that would otherwise sink the evaluation.

---

### ④ Label the Cause — The Ground Truth

**Code:** `src/labeling/retail_rules.py`

**This is the most important stage in the project.** Without knowing the true cause, you cannot measure whether the system got the answer right — no metrics, no results, no thesis.

**The trick: the hour the stockout started tells you the cause.**

| Stockout started at | What it means |
|---|---|
| **06:00, and stock never returns** | Delivery never arrived → **replenishment failure** |
| **06:00, but stock returns later** | Delivery arrived late → **late replenishment** |
| Later in the day, after unusually fast selling | **Demand surge** drained the shelf |
| Later, but selling was normal, and it happens often | **Chronic under-stocking**, not an event |

> **Validation finding.** 35.29% of stores that open without stock are restocked during the day. The original two-way rule was too coarse and was split into two classes — a correction reported in the thesis.

Measured in your data:

| Onset hour | Share | Reading |
|---|---|---|
| **06 (opening)** | **7.8%** | Supply failure |
| 10–15 | 38.7% | Midday depletion |
| **16–18** | **28.5%** | Evening rush — demand surge |

The distribution has two clear peaks, and they mean structurally different things. **That separation is your ground truth, and it comes free from the data.**

Cases that don't fit any rule are labelled `AMBIGUOUS` and kept — they become the test for whether the system knows when to say *"I don't know"*.

**Measured result across 351,739 disruption cases:**

| Class | Count | Share |
|---|---|---|
| REPLENISHMENT_FAILURE | 82,683 | 23.51% |
| CHRONIC_UNDERSTOCK | 71,308 | 20.27% |
| DEMAND_SURGE_PROMO | 69,613 | 19.79% |
| DEMAND_SURGE_UNEXPLAINED | 46,324 | 13.17% |
| AMBIGUOUS *(abstention set)* | 41,400 | 11.77% |
| DEMAND_SURGE_WEATHER | 23,183 | 6.59% |
| LATE_REPLENISHMENT | 17,228 | 4.90% |

**310,339 attributable cases. Majority-class floor: 26.64%** — every method must beat this.

**Insight you get:** Root-cause labels for thousands of real cases, derived arithmetically rather than guessed. This is your strongest claimed contribution — no public benchmark for this exists.

---

### ⑤ Build the Chains

**Code:** `src/labeling/feedback.py`

A single cause isn't multi-hop. You expand each labelled case into a full chain.

**Your headline chain — 6 hops, all real:**

```
Heavy rain
  → customers buy more than usual
    → shelf empties early
      → long stockout
        → recorded sales look LOW (nobody could buy)
          → tomorrow's replenishment is under-ordered
            → store opens empty again
```

This is a genuine **feedback loop**: the stockout hides the real demand, which causes the next stockout. It's documented in FreshRetailNet's own design, and no prior work has benchmarked recovering it.

**Insight you get:** Proof that real multi-hop causality exists in this data — plus the single most interesting finding in your thesis.

**Confirmed: 11,303 cases**, spanning 9,176 store-product series, 875 stores and all 18 cities, averaging 15.29 hours without stock.

---

### ⑥ Build the Causal Graph

**Code:** `src/graph/` → Neo4j

Three filters, in order:

1. **Time** — a cause must happen *before* its effect. Free, and removes most false links.
2. **Logic** — a hand-written list of which links are even allowed (rain can cause a stockout; a stockout cannot cause rain).
3. **Statistics** — measure how strongly each cause actually predicts each effect, and delete links that fail significance testing.

**Insight you get:** A map of which causes really lead to which effects in this business — with numbers attached, not opinions. Some expected links will turn out to be weak. That itself is a finding worth reporting.

---

### ⑦ Retrieve Paths

**Code:** `src/retrieval/`

Start at the symptom, walk *backwards* through the graph, collect candidate explanation paths, keep the best ones.

**No GenAI in this stage.** Pure graph walking.

**Critical check before going further:** is the correct answer even among the paths we retrieved?

| recall@10 | What to do |
|---|---|
| Above 80% | Continue |
| 50–80% | Widen the search, retry |
| Below 50% | **Stop.** The graph is wrong — go back to ⑥ |

**Insight you get:** Whether the problem is solvable at all before spending weeks on prompts. If the right answer isn't retrieved, no prompt can recover it.

---

### ⑧ The GenAI Layer

**Code:** `src/reasoning/`

The language model gets exactly **three jobs**:

1. **Rank** — pick the most convincing path from the candidates
2. **Explain** — write it in plain business language a planner can act on
3. **Abstain** — say *"insufficient evidence"* when nothing fits

**The model does NOT discover causality.** That comes from stages ⑥ and ⑦. This matters because there's published criticism that language models fake causal reasoning — your design assumes that criticism is correct and works around it.

**Anti-hallucination:** every sentence must cite the graph link it came from. If it cites a link that doesn't exist, that's automatically caught and counted.

**Insight you get:**
- How often the model invents evidence (your headline safety number)
- Whether it knows what it doesn't know
- Whether its stated confidence matches its actual accuracy

---

### ⑨ Compare Against Baselines

**Code:** `src/evaluation/`

Each baseline removes one piece, to prove that piece is earning its place.

| # | Baseline | Question it answers |
|---|---|---|
| EXP-00 | Always guess the most common cause | **The floor — measured at 26.64%.** Nothing below this is meaningful |
| EXP-01 | LLM alone, raw data, no graph | Does the graph help at all? |
| EXP-02 | Normal search-based RAG | Does *structure* beat *similarity*? |
| EXP-03 | Statistics only, no LLM | Does the LLM add anything? |
| EXP-04 | Graph walking only, no LLM | Does reasoning beat plain traversal? |
| **EXP-05** | **Full proposed system** | **The thesis** |

**Insight you get:** Hard evidence for which components matter. If EXP-04 matches EXP-05, the GenAI is decorative and you must say so — an honest negative result is still a result.

---

### ⑩ Test on the Other Two Datasets

**Code:** same engine, different data.

| Run | Domain | Symptom | Cause candidates |
|---|---|---|---|
| EXP-06 | Delivery (LaDe) | Late delivery | Courier overload, area congestion, station backlog |
| EXP-07 | Supplier network | Firm disrupted | Which upstream firm, through which path |

For the supplier network you inject a failure and trace it downstream. The **network is real** (6,495 firms, 1,117 of them with 3-tier downstream reach) — only the failure event is simulated, and you say so.

**Insight you get:** Whether one framework generalises across three very different supply chain problems. This directly answers the criticism in your literature review that all prior work is locked to one domain.

---

## What Insights the Thesis Will Deliver

### Findings about the data

1. **Stockouts are mostly routine, not disruptions** — 44.3% of store-days have one. Defining a real disruption needs a per-store baseline, not a global rule.
2. **Raw business metrics can't diagnose causes** — discount, promotion and weather averages are nearly identical across supply failures, demand surges and normal days. Deviation-based features are required.
3. **Timing reveals cause** — 7.8% of stockouts are present at opening (a supply failure), while a second peak at 16:00–18:00 is demand-driven. The same symptom, two different causes, separable by *when* it started.
4. **Stockouts cause future stockouts** — the censored-demand feedback loop is measurable and traceable across days.

### Findings about the method

5. **Does the knowledge graph improve diagnosis?** EXP-05 vs EXP-01/02.
6. **Does GenAI add value over plain graph walking?** EXP-05 vs EXP-04.
7. **How often does GenAI invent evidence?** Measured directly, not assumed.
8. **Does it know when to stay silent?** Abstention accuracy on ambiguous cases.
9. **Is its confidence trustworthy?** Calibration — does "90% sure" mean right 90% of the time?
10. **Does one framework work across three domains?** Retail, logistics, supplier network.

### Practical output

11. **A working diagnostic tool** — give it a stockout, get back a traced, explained, evidence-cited cause chain.
12. **A reusable benchmark** — labelled multi-hop supply chain cases that don't currently exist publicly. Potentially publishable on its own.

---

## Timeline at a Glance

| Weeks | Stages | Checkpoint |
|---|---|---|
| W0–W1 | ① Load & clean · ② Baselines | Data usable, z-scores separate the classes |
| W2 | ③ Find problems · ④ Label causes · ⑤ Build chains | 🚦 **Ground truth exists** |
| W3 | ⑥ Build graph · start human annotation | Graph queryable |
| W4 | ⑦ Retrieval | 🚦 **Correct answer is retrievable** |
| W5 | ⑧ GenAI layer | One case runs end-to-end |
| W6–W7 | ⑨ Baselines · full experiments | 🚦 **Results exist** |
| W8 | ⑩ Other domains · error analysis · figures | Results chapter done |
| W9 | Write, revise, submit | **2 December 2026** |

**If a checkpoint fails:** W2 → stop and fix, nothing downstream works without it. W4 → widen the search or reduce to shorter chains. W6/W7 → drop the extra domains before dropping the baselines. Never drop the retail dataset.

---

## The Short Version

You are building a system that answers **"why did this go wrong?"** instead of just **"something went wrong."**

Stages ①–⑤ create the answer key. Stages ⑥–⑦ build and search the map of causes. Stage ⑧ makes a language model explain it without making things up. Stages ⑨–⑩ prove it works and that it wasn't luck.

**Build stages ③–⑤ first.** Everything else can be swapped out or simplified; the answer key cannot. Without it you have a demo, not a thesis.
