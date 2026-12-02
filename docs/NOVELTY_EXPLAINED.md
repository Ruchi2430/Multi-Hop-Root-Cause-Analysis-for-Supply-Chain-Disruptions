# What Is New About This Research

## Explained in plain English, with everyday examples

**Who this is for:** anyone — no technical background needed. If you can understand why a shop runs out of milk, you can understand this thesis.

---

## First, what is the research actually about?

Imagine you manage 900 grocery stores.

Every morning you get a report. It says: *"Store 412 ran out of tomatoes yesterday."*

That's useful — but only slightly. Because the report tells you **what** happened. It doesn't tell you **why**.

And "why" could be any of these:

- Too many customers came and bought them all
- The delivery truck never arrived
- Someone ordered too few in the first place
- It rained, and people bought more soup vegetables than usual
- The store has been quietly running short for weeks and nobody noticed

Each of those needs a *completely different* fix. Chasing the delivery company is useless if the real problem was that someone ordered too little. Ordering more is useless if the truck isn't arriving.

**This research builds a system that answers the "why".** Not just *"you ran out of tomatoes"* — but *"you ran out of tomatoes because it rained, more customers came than usual, the shelf emptied by 3pm, and because the shelf was empty the computer thought demand was low, so it ordered too few for today as well."*

That's a **chain of causes**, not a single cause. Following that chain backwards is what "multi-hop root cause analysis" means. Six words that just mean: *follow the breadcrumbs back to the real culprit.*

---

# The Six New Ideas

---

## 💡 Idea 1 — The clock tells you the cause

### The idea in one line

**The time of day a shop runs out tells you *why* it ran out.**

### The everyday example

Think about your local bakery.

**Scenario A:** You walk in at **7:00 in the morning**, right when they open. The bread shelf is empty.

What happened? Nobody bought the bread — the shop just opened. So either the baker didn't bake enough last night, or the delivery never came. **This is a supply problem.**

**Scenario B:** You walk in at **4:00 in the afternoon**. The bread shelf is empty.

What happened? They had bread this morning, and customers bought all of it. **This is a demand problem.**

Same empty shelf. Completely opposite causes. And the *only* thing that tells you which is which is **what time it was empty**.

### Why this is new

Until now, if researchers wanted to know why a shop ran out of something, a human being had to sit down and work it out case by case. That's slow. To study a thousand cases, you'd need weeks of someone's time. So most research just used a few hundred examples, or made up fake data.

This research discovered that **the answer is already sitting in the data, in the timing.** The shop's computer already records, hour by hour, whether each product was available. So you can work out the cause for *millions* of cases automatically, without anyone having to judge them one at a time.

And the real data backs it up:

| When the shelf went empty | How often | What it means |
|---|---|---|
| **At opening time (6am)** | **8 out of every 100** | Delivery or restocking failed |
| Through the middle of the day | 39 out of 100 | Gradually sold down |
| **Late afternoon (4–6pm)** | **28 out of every 100** | Evening rush bought it out |

### One thing the checking revealed

The first version of this idea said simply: *empty at opening = the delivery failed.* Testing it on all 4.5 million records showed that was **too simple**. About **36 out of every 100** shops that open with an empty shelf get restocked later the same day.

That is a **late** delivery, not a **missing** one — and a manager would do something different about each. So the idea was refined into two separate cases rather than one.

Finding that your own assumption was partly wrong, and correcting it openly, is a normal and good part of research.

There are two clear "bumps" in that pattern — one first thing in the morning, one in the late afternoon. Those two bumps are two completely different problems.

### Why it matters

It means we can build the first proper **"answer key"** for this kind of problem — thousands of real cases where we genuinely know the right answer. Without an answer key, you can't tell whether a system is working or just sounding confident. Nobody has built one of these before.

---

## 💡 Idea 2 — The customers who vanish from the records

### The idea in one line

**Running out of stock today makes you more likely to run out tomorrow — and the problem quietly feeds itself.**

### The everyday example

Picture a small restaurant.

On Monday, they make **30 portions** of their daily special.

Word gets around, and **50 people** come in wanting it. The first 30 get it. The other **20 people are told it's finished, and they leave.**

Now — what does the till show at the end of the night?

**It shows 30 sold.**

The till has no way to record the 20 people who walked out disappointed. It can only count people who actually paid. Those 20 customers **vanish from the records completely.**

So on Tuesday, the manager looks at the numbers and thinks: *"We sold 30 yesterday. Let's make 30 again."*

But real demand was 50. So Tuesday they run out even faster — say by 6pm instead of 8pm. And that night the till shows only **25 sold**, because there were fewer hours to sell in.

Wednesday the manager makes 25.

**Do you see what's happening?** Every time they run out, the records under-count the real demand. So they order less. So they run out sooner. So the records under-count even more.

The restaurant is slowly starving itself of the one dish everybody wants — **and the numbers on the screen look completely reasonable the whole time.**

### Why this is new

This effect is well known — it even has a name in the industry ("censored demand"). People have studied it for *predicting* sales.

But **nobody has ever treated it as a detective problem.**

That's what this research does. It asks the system to look at today's empty shelf and trace the chain backwards through six steps:

```
It rained on Monday
   ↓
More customers came than usual
   ↓
The shelf emptied by 3pm instead of 9pm
   ↓
Six hours with nothing to sell
   ↓
The till recorded low sales — because nobody COULD buy
   ↓
Tuesday's order was calculated from that low number, so it was too small
   ↓
Tuesday morning the shop opens empty again
```

Six steps. And the real cause — Monday's rain — is six links away from Tuesday's empty shelf. **No existing system can follow a trail that long.**

### Why it matters

This is the kind of problem that costs real businesses real money, quietly, for years. Nobody spots it because every individual number looks fine. It's only visible when you follow the whole chain.

If the system can reliably find these, that's genuinely useful — not just academically interesting.

---

## 💡 Idea 3 — Catching the AI when it makes things up

### The idea in one line

**AI systems confidently invent facts. This research measures exactly how often, instead of hoping it doesn't happen.**

### The everyday example

Imagine you ask a new employee why yesterday's delivery was late.

They don't actually know. But they don't want to look useless, so they say:

> *"The supplier had a problem at their warehouse, and there were roadworks on the M6."*

It sounds completely plausible. It's delivered with confidence. You'd probably believe it.

**But they made it up.** There was no warehouse problem. There were no roadworks. They filled the gap with something that *sounded* right.

AI language models do exactly this, constantly. It's their single biggest weakness. They are built to produce convincing-sounding text, and a convincing lie is easier to produce than an inconvenient "I'm not sure."

Now imagine a different rule. You tell that employee:

> *"Fine — but for every single claim you make, you must show me the specific record it came from. Give me the reference number."*

Suddenly making things up becomes very difficult, because **you can check the reference numbers.** If they cite record #4471 and record #4471 doesn't exist, you've caught them instantly and automatically.

### Why this is new

Most research papers using AI for supply chain problems report how *accurate* the answers were. Very few report how often the AI **invented its evidence.**

This research forces the AI to attach a reference to every single thing it says — and then automatically checks every reference against the real records. Anything invented is caught and counted.

That number — *how often did it make things up* — becomes a headline result of the thesis, sitting right alongside accuracy.

### Why it matters

An AI that is right 80% of the time but invents evidence when it's wrong is **more dangerous** than one that's right 70% of the time and never invents anything. Because you can't tell the difference from the outside. Both sound equally confident.

Anyone who's going to trust one of these systems with real decisions needs to know this number. Almost nobody currently measures it.

---

## 💡 Idea 4 — Teaching the system to say "I don't know"

### The idea in one line

**A system that always gives an answer will confidently give you wrong ones. This one can decline.**

### The everyday example

Think about two doctors.

**Doctor A** always gives you a diagnosis. Every time. Walk in with a headache, walk out with an answer, no matter how vague your symptoms are. Never hesitates.

**Doctor B** usually gives you a diagnosis — but sometimes says: *"Honestly, the symptoms could be several things. I'd rather run a test than guess."*

Which one would you rather have?

**Doctor B**, obviously. Not because they know less — but because when Doctor B *does* give you an answer, you can trust it. Doctor A's confidence means nothing, because it's there whether they know or not.

Almost every AI system today is Doctor A. Ask it anything, it produces an answer. It has no mechanism for hesitating.

### Why this is new

This research gives the system a third option beyond "it was the delivery" or "it was demand":

> **"There isn't enough evidence here to tell you."**

And conveniently, the data provides a perfect test for it. Some stockout cases genuinely don't fit any pattern — unusual, messy, ambiguous. The research sets those aside on purpose and then checks:

**Does the system correctly stay quiet on those? Or does it confidently make something up?**

### Why it matters

In practice, a system used by real planners will produce hundreds of diagnoses a week. Nobody can check them all. So the system needs to flag the ones it isn't sure about — so humans can spend their limited attention where it actually matters.

A system that says "I'm confident about these 80 cases, and unsure about these 20" is far more useful than one that gives 100 answers of unknown reliability.

---

## 💡 Idea 5 — Does what we learned in one place still work somewhere else?

### The idea in one line

**A rule learned in one city, at one time of year, might be completely wrong in a different city six months later. Almost nobody checks.**

### The everyday example

Imagine a shop manager who's worked in **Mumbai** for ten years. They've built up excellent instincts:

> *"When it rains, sell more onions and potatoes. People cook at home."*

That instinct is genuinely good. It's built on a decade of real observation.

Now they get transferred to **Delhi**.

Does the rule still work? Maybe. Maybe not. Different weather patterns, different cooking habits, different shopping routines. Their hard-won instinct might be brilliant — or completely useless.

**Now the second version of the question.** Same manager, same shop, but it's six months later and the season has changed. Does the monsoon rule still apply in winter rain? Probably not in the same way.

This is exactly the risk with any AI system that learns patterns from data. It learns from what it saw. Nobody usually checks whether those patterns **survive a change of place or a change of time.**

### Why this is new

This research does two honest tests that most research skips:

**Test 1 — a different place.** The system learns from 12 cities. Then it's tested on **6 cities it has never seen before.** Does it still work?

**Test 2 — a different time.** The system learns from the first two months of data. Then it's tested on **the third month, which it has never seen.** Does it still work?

That second test asks a question almost nobody in this field has asked: **do these patterns go stale?**

If the answer is yes — if a system trained in spring gets noticeably worse by summer — that's an important practical warning. It means any company using this would need to refresh it regularly, and nobody has told them that.

### Why it matters

It's the difference between saying *"our system works"* and *"our system works, and here's exactly where it stops working."*

The second one is honest, more useful, and frankly more impressive. Any system can be made to look good on the data it learned from. Very few are tested on data they've genuinely never seen.

---

## 💡 Idea 6 — Pulling out links to see which one mattered

### The idea in one line

**To find out which cause really mattered, remove it and see if the answer changes.**

### The everyday example

You arrive at work an hour late. Your boss asks what happened. You say:

> *"There was traffic on the ring road, then my train was delayed, then I couldn't find a parking space."*

Three reasons. All true. But **which one actually made you late?**

Here's how you find out — take them away one at a time and ask what would have happened:

| Remove this | Would you still have been late? | So was it the real cause? |
|---|---|---|
| The parking problem | Yes, still late | **No** — this only cost 5 minutes |
| The traffic | Yes, still late | **No** — you had time to spare |
| **The train delay** | **No — you'd have been on time** | **YES — this was the real cause** |

Now you know. The train delay was the actual culprit. The other two were real, but they didn't change the outcome. If your boss wants to fix the problem, they should look at the train — not at parking.

### Why this is new

The original project plan proposed using two well-known AI explanation tools called SHAP and LIME. Checking carefully revealed a problem: **those tools don't fit this kind of system.** They're designed to explain a different type of model entirely. Using them here would have been a technical mistake that a knowledgeable examiner would spot immediately.

So this research uses the "remove it and see" approach instead. The system gives an explanation chain. Then each link is deliberately deleted, and the system is asked again. If the answer changes, that link was doing real work. If nothing changes, it was decoration.

### Why it matters

It shows *which parts of the explanation are load-bearing.* A planner reading a five-step explanation needs to know which step to actually act on — and this tells them.

It also demonstrates something valuable in a thesis: catching a flaw in your own plan and correcting it, rather than carrying it through to the end.

---

# Putting It All Together

Here's the whole thesis in six sentences:

| # | The idea | In plain words |
|---|---|---|
| 1 | **The clock tells you the cause** | Empty at 7am means a supply problem. Empty at 4pm means a demand problem. |
| 2 | **Vanishing customers** | Running out hides real demand, which causes you to run out again tomorrow. |
| 3 | **Catching invented facts** | Make the AI cite its sources, then check every single one automatically. |
| 4 | **Knowing when to stay quiet** | Let the system say "I don't know" instead of guessing confidently. |
| 5 | **Does it travel?** | Test it in cities and months it has never seen. |
| 6 | **Which link mattered?** | Remove each cause and see whether the answer actually changes. |

---

## Why these six are genuinely worth doing

Being straight about it — these six are not all equally groundbreaking.

**Ideas 1, 2 and 5 are properly new.** Nobody has used the timing of a stockout to build an answer key at this scale. Nobody has treated the vanishing-customer loop as a detective problem to be traced. And almost nobody checks whether these systems go stale over time.

**Ideas 3 and 4 are rare rather than brand new.** Measuring invented facts and allowing the system to stay quiet are established good practice in other fields — but they are seldom done in supply chain research. Doing them here is a fair and defensible contribution.

**Idea 6 is a correction rather than an invention.** It fixes a technical mistake in the original plan. That's not glamorous, but spotting and fixing it is exactly what good research looks like.

---

## What this research will actually be able to say at the end

Not *"we built an AI and it's great."* Something far more useful:

> *"We built a system that traces why a shop ran out of stock — following the trail back through as many as six connected causes.*
>
> *We know how often it's right, because we built an answer key from thousands of real cases.*
>
> *We know how often it makes things up, because we made it cite every claim and checked them all.*
>
> *We know when it stays sensibly quiet instead of guessing.*
>
> *And we know whether it still works in cities it has never seen, and in months it wasn't trained on."*

Every one of those sentences is backed by a number. That's what makes it research rather than a demonstration.
