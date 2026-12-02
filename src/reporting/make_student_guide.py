"""Generate the Student Understanding Guide as a plain black-and-white PDF.

A complete, story-format explanation of the research for a student with limited
technical background. Covers the problem, the gap, every novelty point, the
dataset, the coding flow, all twelve experiments, the comparison story, findings,
real-world use, strengths, limitations, decisions, future work, and viva prep.

Every number in this document was read from the stored artefacts in
results/metrics/ and data/processed/. Nothing is invented.

Run:  python -m src.reporting.make_student_guide
Out:  docs/Student_Understanding_Guide.pdf
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, KeepTogether, PageBreak,
                                PageTemplate, Paragraph, Preformatted, Spacer,
                                Table, TableStyle)

OUT = Path(__file__).resolve().parents[2] / "docs" / \
    "Student_Understanding_Guide.pdf"

BLACK = colors.black
GREY = colors.Color(0.38, 0.38, 0.38)
RULE = colors.Color(0.62, 0.62, 0.62)
FAINT = colors.Color(0.90, 0.90, 0.90)

W, H = A4
LM = RM = 2.1 * cm
TM = 2.0 * cm
BM = 1.9 * cm
CW = W - LM - RM


def S(name, **kw):
    base = dict(name=name, fontName="Times-Roman", fontSize=10.3, leading=14.8,
                textColor=BLACK, spaceBefore=0, spaceAfter=0)
    base.update(kw)
    return ParagraphStyle(**base)


TITLE = S("t", fontName="Times-Bold", fontSize=18, leading=22, spaceAfter=4)
SUB = S("s", fontSize=11, leading=15, textColor=GREY, spaceAfter=4)
H1 = S("h1", fontName="Times-Bold", fontSize=14, leading=18,
       spaceBefore=18, spaceAfter=7)
H2 = S("h2", fontName="Times-Bold", fontSize=11.5, leading=15,
       spaceBefore=12, spaceAfter=5)
H3 = S("h3", fontName="Times-Italic", fontSize=10.5, leading=14,
       spaceBefore=8, spaceAfter=4)
BODY = S("b", spaceAfter=8)
BUL = S("bu", leftIndent=13, bulletIndent=2, spaceAfter=3.5)
CODE = S("c", fontName="Courier", fontSize=8.0, leading=10.8, leftIndent=9,
         spaceBefore=3, spaceAfter=8)
NOTE = S("n", fontSize=9.6, leading=13.4, textColor=GREY, leftIndent=9,
         spaceAfter=8)
QQ = S("q", fontName="Times-Bold", fontSize=10.3, leading=14.5, spaceBefore=7,
       spaceAfter=2)
AA = S("a", fontSize=10.3, leading=14.5, leftIndent=13, spaceAfter=4)
TD = S("td", fontSize=8.9, leading=11.8)
TH = S("th", fontName="Times-Bold", fontSize=8.9, leading=11.8)

F = []


def p(t):
    F.append(Paragraph(t, BODY))


def h1(t):
    F.append(Paragraph(t, H1))


def h2(t):
    F.append(Paragraph(t, H2))


def h3(t):
    F.append(Paragraph(t, H3))


def bul(items):
    for it in items:
        F.append(Paragraph(it, BUL, bulletText="•"))
    F.append(Spacer(1, 5))


def code(t, cap=None):
    blk = [Preformatted(t.strip("\n"), CODE)]
    if cap:
        blk.append(Paragraph(cap, NOTE))
    F.append(KeepTogether(blk))


def note(t):
    F.append(Paragraph(t, NOTE))


def qa(q, a):
    F.append(KeepTogether([Paragraph(q, QQ), Paragraph(a, AA)]))


def table(rows, widths=None, head=True):
    data = []
    for i, r in enumerate(rows):
        st = TH if (head and i == 0) else TD
        data.append([Paragraph(str(c), st) for c in r])
    t = Table(data, colWidths=widths, hAlign="LEFT")
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 3),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
             ("LEFTPADDING", (0, 0), (-1, -1), 4),
             ("RIGHTPADDING", (0, 0), (-1, -1), 4),
             ("GRID", (0, 0), (-1, -1), 0.3, FAINT)]
    if head:
        style += [("LINEBELOW", (0, 0), (-1, 0), 0.7, RULE),
                  ("BACKGROUND", (0, 0), (-1, 0), colors.Color(.96, .96, .96))]
    t.setStyle(TableStyle(style))
    F.append(t)
    F.append(Spacer(1, 9))


# ===========================================================================
# COVER
# ===========================================================================
F.append(Paragraph("Student Understanding Guide", TITLE))
F.append(Paragraph("Thesis Coding and Experiments, explained as a story", SUB))
F.append(Paragraph(
    "<b>Thesis:</b> GenAI-Based Multi-Hop Root Cause Analysis for Supply Chain "
    "Disruptions", SUB))
F.append(Spacer(1, 10))
p("<b>How to use this document.</b> Read it from start to finish once. It is "
  "written as a story: first the problem, then why old methods were not "
  "enough, then the new ideas, then how the data and system were built, then "
  "every experiment in order, then what we learned. It does not explain code "
  "line by line. It explains <i>why</i> each piece of code exists, so you can "
  "talk about the work confidently without memorising anything.")
p("<b>One promise.</b> Every number here was taken from the saved result files "
  "of the actual experiments. Nothing is guessed.")

# ===========================================================================
h1("Part 1. The Research Story")
# ===========================================================================
h2("1.1 The real problem")
p("Picture a supermarket. It is four in the afternoon and the spinach shelf is "
  "empty. A computer system somewhere notices this, adds one to a counter, and "
  "writes a line in a report: <i>store 412, product 77, out of stock today</i>.")
p("That line tells you <b>what</b> happened. It does not tell you <b>why</b>. "
  "And why is the only part anybody can actually do something about.")
p("In fresh grocery there are really only six reasons a product runs out. The "
  "important thing is that each reason belongs to a completely different team "
  "in the company:")
table([
    ["Real reason", "Who must fix it", "What they would change"],
    ["The delivery never arrived", "Logistics", "Chase the carrier, add a backup route"],
    ["The delivery arrived late", "Distribution scheduling", "Change the delivery time slot"],
    ["It rained, so people bought more", "Demand planning", "Put weather into the forecast"],
    ["A promotion sold faster than expected", "Trade planning", "Fix the promotion uplift model"],
    ["The store always gets too little", "Inventory planning", "Raise the safety stock level"],
    ["It sold fast and nothing explains it", "Category management", "Send a human to investigate"],
], widths=[5.6 * cm, 4.2 * cm, 7.0 * cm])

h2("1.2 Who faces this problem")
p("Three groups of people:")
bul([
    "<b>Store managers</b> see the empty shelf but cannot see the cause, "
    "because the cause often happened in a warehouse two days ago.",
    "<b>Planning teams</b> get a list of thousands of stockouts every week "
    "with no indication of which ones are their fault.",
    "<b>Customers</b> simply do not find what they came for, and in fresh food "
    "they usually do not come back later for it. That sale is gone forever."])

h2("1.3 Why it matters, and why nobody solves it by hand")
p("A single supermarket chain in this study has <b>898 stores</b> carrying "
  "<b>865 products</b>. That produces more stockout events in one week than a "
  "planning team could read in a month.")
p("So in real life almost none of these events are diagnosed at all. They get "
  "counted, added up, and reported as an average: <i>\"stockouts are up 6% in "
  "the north region.\"</i> But the actionable cause has been averaged away. "
  "Nobody can act on an average.")

h2("1.4 What happens if it is not solved")
bul([
    "The same mistake repeats every week, because nobody ever found out what "
    "the mistake was.",
    "Fixes get aimed at the wrong team, so money and time are spent and the "
    "problem stays.",
    "Worst of all, a hidden loop forms. When a shelf is empty, the recorded "
    "sales look low. The forecast reads that low number and orders even less "
    "tomorrow. So the shelf is empty again. <b>The stockout causes the next "
    "stockout.</b> We found this pattern in 11,303 real cases."])

# ===========================================================================
h1("Part 2. The Research Gap")
# ===========================================================================
h2("2.1 What people were already doing")
p("Existing supply chain systems are built around <i>detection</i>. They are "
  "very good at noticing a stockout, counting stockouts, ranking stores by how "
  "many they have, and raising an alarm when a number crosses a line. All of "
  "that answers \"did it happen?\"")
p("Where researchers have tried to automate the diagnosis, they usually "
  "treated it as a <b>classification problem</b>: look at the event, output "
  "one cause label.")

h2("2.2 What was missing — three gaps")
h3("Gap 1. There was no shared test set, and you cannot make one by hand")
p("To check whether a system gives the right explanation, you must already "
  "know the right explanation. Nobody writes it down. Company systems record "
  "the symptom in huge detail and the cause not at all.")
p("Could you label some by hand? One case means reading 24 hourly numbers, "
  "comparing them with what is normal for that exact store and product, "
  "checking the weather and the promotions, then choosing between six "
  "explanations. Five minutes if you are fast. One thousand cases is 83 hours "
  "of expert time — and 1,000 cases is still far too few to build "
  "statistics from.")
p("Because of this, every past study used its own private labels. So no two "
  "studies could be compared, and the field could not build on itself.")

h3("Gap 2. One label is not a useful answer")
p("A label says <i>what</i>. It does not say <i>through what</i>. And it is "
  "the steps in between that tell you which process broke and therefore which "
  "team should act.")
p("There is a second problem that nobody had noticed, and our results proved "
  "it: <b>naming the cause correctly and explaining the route correctly are "
  "almost unrelated skills.</b> The method in our study that was best at "
  "naming the cause recovered almost none of the middle steps. So a research "
  "field that only measures label accuracy cannot even see this.")

h3("Gap 3. AI explanations were judged on whether they sounded convincing")
p("Systems that write causal explanations are usually judged by asking a "
  "person \"does this sound right?\" But <b>sounding right is not the same as "
  "being right</b>, and a fluent made-up answer scores very well on sounding "
  "right. Almost nobody checked whether each individual claim matched real "
  "evidence.")

h2("2.3 How our research connects to these gaps")
p("The three gaps map directly onto the three things this thesis built:")
table([
    ["Gap", "What we built"],
    ["No test set, hand labelling impossible",
     "A way to <b>derive</b> the answer key from the data itself, giving "
     "310,339 labelled cases at zero labelling cost"],
    ["One label is not useful",
     "A system that returns the whole <b>chain</b> of causes, measured by six "
     "separate chain-quality scores"],
    ["Explanations judged on sounding convincing",
     "Every sentence must <b>cite a specific piece of evidence</b>, and the "
     "computer checks every citation automatically"],
], widths=[5.6 * cm, 11.2 * cm])

F.append(PageBreak())
# ===========================================================================
h1("Part 3. The New Ideas (Novelty), One by One")
# ===========================================================================
p("There are ten. The first four were planned before the work started. The "
  "other six came out of actually doing it, which is normal and honest to "
  "say. Each one is explained in the same five steps.")

NOV = [
 ("Novelty 1. The clock tells you the cause",
  "If you draw a graph of what hour of the day stockouts begin, you do not get "
  "one smooth hump. You get <b>two clear peaks</b>: 7.8% start right at "
  "opening time, and 28.5% start between 4pm and 6pm.",
  "It solved the answer-key problem. A shelf already empty when the doors open "
  "<i>cannot</i> have been emptied by customers, because no customer has been "
  "in yet. A shelf that was full at opening and empty at 4pm was eaten by "
  "demand. Two peaks, two completely different failures.",
  "A simple rule in code combines the onset hour with five other measured "
  "numbers and outputs one of six causes. No AI, no training, just arithmetic "
  "anyone can check.",
  "A basic approach would pay people to label a few hundred cases. This gives "
  "<b>310,339 labelled cases for free</b>, and because it is a written rule, "
  "another researcher can reproduce exactly the same labels.",
  "Any company with hourly stock records could run this tomorrow and get a "
  "labelled history of its own failures, without hiring anyone."),

 ("Novelty 2. Give the whole chain, not one label",
  "Instead of answering \"demand surge\", the system answers with the ordered "
  "sequence of steps from the root cause to the empty shelf.",
  "It solves the \"so what do I do?\" problem. A chain points at the step that "
  "should be fixed, which is often three steps upstream of the symptom.",
  "Gold chains are stored for every case, and six different scores measure how "
  "well a predicted chain matches: how many nodes overlap, whether the order "
  "is right, and whether the middle steps were found.",
  "Measuring only label accuracy hides a huge weakness. Our statistical method "
  "scored 91% on labels and recovered only <b>5%</b> of the middle steps. You "
  "would never have known.",
  "For the feedback loop cases, the chain shows the forecast is the thing to "
  "fix. A label saying \"demand surge\" would send you to the wrong place."),

 ("Novelty 3. Make the AI prove every claim",
  "Every sentence the AI writes must quote the identity code of the specific "
  "evidence link it used, from a table given to it in the prompt. The computer "
  "then checks every single quote.",
  "It solves AI making things up. Instead of asking a human \"does this sound "
  "right?\", the computer asks \"does this evidence actually exist?\"",
  "A twelve-line function compares every quoted code against the real list of "
  "links and reports the percentage that are genuine.",
  "A convincing invented explanation passes a human plausibility check easily. "
  "It cannot pass this one.",
  "In a real company, a planner can click any sentence and see the evidence "
  "behind it. That is the difference between a tool people trust and a tool "
  "people ignore."),

 ("Novelty 4. Let it say \"I don't know\", and measure what that costs",
  "The system is allowed to answer \"insufficient evidence\" instead of "
  "guessing.",
  "It solves confident wrong answers, which are more dangerous than admitted "
  "ignorance because somebody acts on them.",
  "The AI is told in the prompt to refuse rather than pick the least bad "
  "option, and refusals are counted separately.",
  "Most papers present this as a free good thing. We <b>measured the price</b>. "
  "Turning refusal off actually <i>raised</i> accuracy by 3.67 points, because "
  "the cases it refuses are all in one difficult group.",
  "A company can now make an informed choice: do we want 3.67 points more "
  "accuracy, or do we want the system to flag the cases a human should see?"),

 ("Novelty 5. A test for whether your own test set is cheating",
  "We deliberately built one extra method whose only job is to score 100% and "
  "prove a point.",
  "It solves a hidden danger in our own research. Our labels come from a rule. "
  "Any method using the same numbers as that rule is really just rebuilding "
  "the rule, not reasoning. Normally this is invisible.",
  "We fitted a statistical method on the labelling rule's own numbers using "
  "<b>the rule's own cut-off values</b>. It scored exactly 100%. The same "
  "method with cut-offs learned from data instead scored 91%.",
  "That 100% is arithmetic, not intelligence. Knowing this lets us read the "
  "91% honestly instead of being impressed by it.",
  "Any researcher using rule-made labels anywhere in machine learning can run "
  "this same check and find out how much of their score is real."),

 ("Novelty 6. Test whether each explanation step actually does any work",
  "For every step in an explanation, we delete that step and re-run the "
  "search, to see if the conclusion changes.",
  "It solves padded explanations. An explanation can be completely true and "
  "still contain steps you could remove with no effect, which makes it look "
  "more thoughtful than it is.",
  "100 steps were tested. 85% were <b>critical</b> (removing them destroys the "
  "answer), 15% were <b>rerouted</b> (another path reaches the same answer), "
  "and <b>0% were useless</b>.",
  "Judging explanations by whether they sound good cannot ask this question at "
  "all. This needs no human raters and no AI calls, so it is cheap and "
  "repeatable.",
  "It also proved the test works: all 15 rerouted steps were the same node, "
  "and the reason was a design change we had made earlier. The test "
  "rediscovered our own decision without being told about it."),

 ("Novelty 7. We measured that the AI is not repeatable, even set to zero",
  "We set the AI's randomness setting to 0.0, gave it a fixed seed, and ran "
  "the same experiment three times. It gave different answers.",
  "It solves people claiming small improvements that are really noise.",
  "Every experiment was run three times with seeds 42, 43 and 44. The three "
  "runs agreed on only <b>62% to 83%</b> of cases depending on the method.",
  "This sets a <b>noise floor of about 4 percentage points</b>. We refuse to "
  "claim any difference smaller than that anywhere in the thesis. Most papers "
  "report one run and do not know this number.",
  "Two of our runs both scored exactly 76.00% while disagreeing on 19 cases. "
  "If you compare two systems using one run each, you may just be reporting "
  "which run you happened to execute."),

 ("Novelty 8. We took our own system apart and reported the useless parts",
  "Five experiments each remove one piece of our own design to see if that "
  "piece was earning its place.",
  "It solves the problem that papers describe systems with many clever parts "
  "and never show which parts matter.",
  "Each piece was switched off in a configuration file and the whole "
  "experiment re-run three times.",
  "Two of our own components turned out to contribute <b>nothing measurable</b>: "
  "the carefully calculated evidence strengths, and searching deeper than "
  "three steps. We reported both.",
  "Anyone building this system can now skip two expensive components and get "
  "the same result. That is directly useful, and only honest reporting "
  "provides it."),

 ("Novelty 9. We locked half the test away and did not look at it",
  "Of 200 test cases, we used the first 100 for all our development and "
  "decisions, and <b>never looked at the other 100</b> until the very end.",
  "It solves accidentally tuning your system until it fits your test set, "
  "which everybody does without noticing.",
  "We ran the final comparison once on the untouched half, changing nothing.",
  "The result was humbling and valuable. Our advantage over a cheap simple "
  "method at naming causes <b>disappeared completely</b>, while our advantage "
  "at building chains <b>roughly doubled</b>.",
  "This tells you which of our claims to believe. Effects that get stronger on "
  "data you never looked at are real."),

 ("Novelty 10. Measure it the way it would really be used",
  "Rather than forcing the system to answer every case, we measured how "
  "accurate it is when allowed to answer only the cases it is confident about.",
  "It solves the gap between research and reality. No company wants a system "
  "that answers everything; they want confident cases automated and the rest "
  "sent to a person.",
  "We slowly raised the confidence bar and recorded accuracy and how many "
  "cases were still being answered.",
  "At the chosen bar our system answers about <b>40% of cases at 92–98% "
  "accuracy</b>. The statistical method, although more accurate overall, has a "
  "<b>flat</b> curve — raising its bar does not improve it, so it cannot "
  "be used this way at all.",
  "This is the finding that makes our system deployable even though it loses "
  "the headline accuracy comparison."),
]

for title, new, solved, how, better, real in NOV:
    h2(title)
    bul([f"<b>What was new:</b> {new}",
         f"<b>What problem it solved:</b> {solved}",
         f"<b>How it was implemented:</b> {how}",
         f"<b>Why it is better than a basic approach:</b> {better}",
         f"<b>Real-world use:</b> {real}"])

F.append(PageBreak())
# ===========================================================================
h1("Part 4. The Dataset, in Simple Words")
# ===========================================================================
h2("4.1 What we used and why")
p("We used a public research dataset called <b>FreshRetailNet-50K</b>. Before "
  "choosing it we scored three candidate datasets against ten requirements "
  "written down in advance. It scored 29 out of 30. The other two scored 10 "
  "and 9, and we rejected them.")
p("The reason the other two failed is important and simple: <b>they do not "
  "record the empty shelf hour by hour.</b> Without that, you would first have "
  "to guess that a stockout happened, and then guess its cause — a guess "
  "built on a guess. Our whole answer key depends on knowing the exact hour, "
  "so those datasets could never have worked.")

h2("4.2 What is inside it")
table([
    ["Thing", "Amount"],
    ["Rows (one store + one product + one day)", "4,500,000"],
    ["Hourly readings in total", "about 108,000,000"],
    ["Cities", "18"],
    ["Stores", "898"],
    ["Products", "865"],
    ["Days covered", "90 (28 March to 25 June 2024)"],
], widths=[9.5 * cm, 7.3 * cm])

h2("4.3 The columns that mattered most")
bul([
    "<b>hours_stock_status</b> — 24 yes/no flags saying whether the "
    "product was available each hour. <b>This is the symptom.</b> Everything "
    "starts here.",
    "<b>hours_sale</b> — 24 numbers saying how many units sold each hour. "
    "This tells us whether demand was unusual.",
    "<b>precpt</b> — rainfall. The weather cause depends on this.",
    "<b>discount</b> and <b>activity_flag</b> — whether a promotion was "
    "running.",
    "<b>holiday_flag</b> — whether it was a public holiday.",
    "<b>store_id, product_id, city_id, dt</b> — who and when, needed to "
    "compare each series against its own history and to hold out whole cities "
    "and whole weeks for testing.",
    "<b>stock_hour6_22_cnt</b> — the dataset's own count of out-of-stock "
    "hours. We did not use it for labelling; we used it to <b>check our own "
    "counting was correct</b>, and it caught a real mistake."])
note("That check mattered. Our first attempt had an off-by-one error in the "
     "shop opening hours, which made the code think products had been restocked "
     "mid-day when they had not. Since \"restocked mid-day\" is exactly what "
     "separates a late delivery from a failed delivery, this error would have "
     "corrupted the most important part of the answer key.")

h2("4.4 How the data was prepared, step by step")
p("<b>Step one: decide what counts as a real problem.</b> Here is a trap that "
  "would have ruined the whole thesis. In fresh grocery, <b>44.3% of all rows "
  "contain some stockout</b>. Selling out is normal business. If you call all "
  "of that a disruption, you have declared half your data broken and nothing "
  "you measure afterwards means anything.")
p("So a disruption is defined <i>relative to itself</i>:")
code("""
df["is_disruption"] = (df.oos_hours > p90) & (df.oos_hours >= 3)
""", "Longer than this exact store-and-product's own 90th percentile, AND at "
     "least 3 hours. Both conditions required. A product that always sells out "
     "by noon is not punished for doing so.")
p("That takes 44.3% of rows down to <b>7.82%</b> — 351,739 genuinely "
  "abnormal cases.")
p("<b>Step two: measure six things about each case</b>, every one compared "
  "against that store and product's own history rather than a company-wide "
  "average: the hour it went empty, how long it stayed empty, how fast it was "
  "selling versus its own normal rate, how unusual the rain was for that city, "
  "how often it ran out in the past week, and whether stock returned during "
  "the day.")
p("<b>Step three: apply the rule.</b> This is the centre of the thesis, and it "
  "is deliberately simple to read:")
code("""
surge   = df.rate_z      > 1.0      # selling abnormally fast for itself
promo   = (df.discount   < 1.0) | (df.activity_flag == 1)
wet     = df.precpt_z    > 1.0      # unusually wet for that city
chronic = df.oos_freq_7d > 0.3      # out of stock most of last week
opens   = df.onset      == 6        # already empty when doors opened

df["derived_label"] = np.select(
    [opens & ~df.midday_restock,   opens & df.midday_restock,
     ~opens & surge & wet,         ~opens & surge & promo,
     ~opens & surge,               ~opens & ~surge & chronic],
    ["REPLENISHMENT_FAILURE",      "LATE_REPLENISHMENT",
     "DEMAND_SURGE_WEATHER",       "DEMAND_SURGE_PROMO",
     "DEMAND_SURGE_UNEXPLAINED",   "CHRONIC_UNDERSTOCK"],
    default="AMBIGUOUS")
""", "Read the first two branches again slowly. Empty at opening and never "
     "restocked = the delivery failed. Empty at opening but restocked by "
     "midday = the delivery was merely late. Same symptom, different team, "
     "different fix.")
p("Notice the last word: <b>AMBIGUOUS</b>. Cases that match no rule are not "
  "thrown away. They are kept as the test of whether the system can admit it "
  "does not know.")

h2("4.5 What came out")
table([
    ["Cause", "Cases", "Share"],
    ["REPLENISHMENT_FAILURE (delivery never came)", "82,683", "23.51%"],
    ["CHRONIC_UNDERSTOCK (always gets too little)", "71,308", "20.27%"],
    ["DEMAND_SURGE_PROMO (promotion)", "69,613", "19.79%"],
    ["DEMAND_SURGE_UNEXPLAINED (fast, no reason found)", "46,324", "13.17%"],
    ["AMBIGUOUS (kept for the \"I don't know\" test)", "41,400", "11.77%"],
    ["DEMAND_SURGE_WEATHER (rain)", "23,183", "6.59%"],
    ["LATE_REPLENISHMENT (delivery came late)", "17,228", "4.90%"],
    ["<b>Total with a cause</b>", "<b>310,339</b>", "88.23%"],
], widths=[9.5 * cm, 3.6 * cm, 3.7 * cm])

h2("4.6 Freezing the test set")
p("From those cases, 200 were sampled as the test set, balanced by cause and "
  "by how long the chain is. Then the file was locked:")
code("""
h = sha256(gold_200.parquet).hexdigest()[:16]
assert h == 'bfeb38a57954b3db', 'GOLD SET CHANGED'
""", "Every experiment checks this before it is allowed to score anything.")
p("This sounds like paperwork. It is actually the most important discipline in "
  "the project. Without it, a disappointing week quietly tempts you into "
  "adjusting the test set until the numbers look better, and you will not even "
  "notice you are doing it.")
p("Of the 200 cases, <b>125 have chains of three steps or more</b> (so chain "
  "quality can be measured), and <b>40 come from a month held out of "
  "everything else</b>. The first 100 were used for all development. The last "
  "100 were locked away.")

F.append(PageBreak())
# ===========================================================================
h1("Part 5. The Complete Coding Flow, as a Story")
# ===========================================================================
p("Here is the whole system as one journey. Notice that the AI appears very "
  "late and is given very little to do. That is deliberate.")
code("""
RAW DATA              4.5 million rows of hourly shop records
    |
    v
FIND THE PROBLEMS     keep only abnormal stockouts     -> 351,739 cases
    |
    v
MEASURE SIX THINGS    all relative to each item's own history
    |
    v
APPLY THE RULE        assign a cause and a chain       -> 310,339 labelled
    |
    v
FREEZE THE TEST       200 cases, hashed and locked
    |
    v
BUILD THE MAP         3 filters: time, logic, statistics -> 13 links
    |
    v
CHECK IT IS POSSIBLE  can we even reach the right answer? -> 91% yes
    |
    v
SEARCH BACKWARDS      from empty shelf towards root causes -> candidate chains
    |
    v
THE AI CHOOSES        rank, explain with citations, or refuse
    |
    v
VERIFY EVERY CLAIM    does the quoted evidence actually exist?
    |
    v
RUN 12 EXPERIMENTS    each removing one piece, 3 times each
    |
    v
COMPARE AND CONFIRM   statistics, then the untouched 100 cases
    |
    v
FINAL FINDINGS
""")

h2("Stage by stage: what went in, what came out, and why it was needed")
table([
    ["Stage", "Input", "Output", "Why needed"],
    ["Find the problems", "4.5M rows", "351,739 cases",
     "Stop calling normal selling-out a disruption"],
    ["Measure six things", "351,739 cases", "same cases + 6 numbers",
     "A number only means something compared to normal"],
    ["Apply the rule", "6 numbers", "310,339 labelled + 41,400 unclear",
     "This is the answer key. Nothing can be tested without it"],
    ["Freeze the test", "labelled cases", "200 locked cases",
     "Stop yourself from cheating later"],
    ["Build the map", "40,000 mixed cases", "13 links with strengths",
     "You need to know which causes lead to which effects"],
    ["Check it is possible", "the map + 200 cases", "91% reachable",
     "If the answer can't be found, no prompt will help"],
    ["Search backwards", "one case + the map", "ranked candidate chains",
     "This is where the chains come from, not the AI"],
    ["The AI chooses", "candidates + evidence", "one chain + explanation",
     "Only the AI can judge which chain fits THIS case"],
    ["Verify every claim", "AI output + map", "grounding score",
     "Otherwise the safety claim is empty words"],
    ["Run 12 experiments", "all of the above", "metrics per method",
     "To know which pieces actually matter"],
    ["Compare and confirm", "all metrics", "final findings",
     "To separate real effects from luck"],
], widths=[3.1 * cm, 3.3 * cm, 4.0 * cm, 6.4 * cm])

h2("The three stages students usually ask about")
h3("Why include normal days when building the map?")
p("The map is built from 40,000 cases: <b>20,000 failures and 20,000 "
  "completely normal days</b>. That second half feels wasteful and is "
  "essential. If you only feed it failures, then every case in your data has "
  "already failed, the chance of failure is 100%, and every relationship you "
  "measure collapses to meaning nothing. The normal days give you something to "
  "compare against.")

h3("Why not reuse the rule's own numbers in the map?")
p("This is the subtlest trap in the project. The labels came from a rule with "
  "cut-off values in it. If the map then uses the <i>same</i> cut-offs, the "
  "system can rebuild the answer by arithmetic. It would score brilliantly and "
  "prove nothing. So the map learns its own cut-offs from training data:")
code("""
labelling rule :  out-of-stock frequency > 0.30     rain z-score > 1.0
map learned    :  out-of-stock frequency > 0.5714   rain > 5.6053 mm
""", "Same quantities, deliberately different cut-offs. The system is never "
     "handed the answer key's own numbers.")

h3("What does \"search backwards\" actually do?")
bul([
    "Work out which steps this case's evidence supports, using the learned "
    "cut-offs.",
    "Start at the empty shelf and follow links <b>backwards</b>, only through "
    "steps that are active in this case.",
    "Never revisit a step already on the path. The map contains a deliberate "
    "loop, so without this the search would run forever.",
    "Never follow more than 50 incoming links from one step.",
    "Keep only the best 20 partial paths at each stage.",
    "Stop a path when it reaches something that counts as a root cause.",
    "Return the finished paths, ranked by combined strength."])
p("No AI has been used yet. This is all map-walking, and it takes less than a "
  "thousandth of a second.")

F.append(PageBreak())
# ===========================================================================
h1("Part 6. The Tools We Used and Why")
# ===========================================================================
table([
    ["Tool", "What it does", "Why we chose it", "Where it fits"],
    ["<b>openai/gpt-oss-20b</b> (the AI)",
     "Reads text and writes a structured answer",
     "Small, open-weight, free to call. We needed many runs on a tiny budget",
     "Only in the final choosing-and-explaining step"],
    ["<b>Groq</b>", "The service that runs the AI for us",
     "Free tier and very fast",
     "Every AI call goes through it"],
    ["<b>all-MiniLM-L6-v2</b> (embeddings)",
     "Turns a case description into 384 numbers so similar cases can be found",
     "Small, fast, runs on a normal laptop with no internet",
     "Only in the similar-cases comparison method"],
    ["<b>Conditional lift</b>",
     "Measures how much more often an effect happens when a cause is present",
     "Simple, explainable, and you can put a confidence range on it",
     "Deciding which links go in the map"],
    ["<b>Fisher exact test</b>",
     "Checks whether a measured link could just be luck",
     "Correct even with small counts, unlike the usual approximation",
     "Filtering the map's links"],
    ["<b>Benjamini-Hochberg</b>",
     "Corrects for testing many links at once",
     "Testing 20 links means one looks real by chance; this fixes that",
     "Final filter on the map"],
    ["<b>Beam search</b>",
     "Explores many paths but keeps only the best few",
     "Checking every possible path would be far too slow",
     "Finding candidate chains"],
    ["<b>McNemar exact test</b>",
     "Compares two methods on the same cases",
     "Both methods see identical cases, so a paired test is both correct and "
     "more sensitive",
     "Every head-to-head comparison"],
    ["<b>Cochran's Q / Friedman</b>",
     "Asks whether ANY of the methods differ, before comparing pairs",
     "Comparing pairs without this invites the objection that you got lucky",
     "Before any pairwise claim"],
    ["<b>Nemenyi test</b>",
     "Ranks all methods while controlling error across all 15 pairs",
     "Gives one honest ranking instead of 15 separate claims",
     "Final chain-quality ranking"],
    ["<b>Holm-Bonferroni</b>",
     "Tightens the bar when you make many claims",
     "We report about 40 tests; some would look real by chance",
     "Applied twice: across runs, and across claims"],
    ["<b>pandas / numpy</b>", "Hold and calculate on large tables",
     "Standard, fast enough for 4.5 million rows", "Everywhere"],
    ["<b>scipy / statsmodels</b>", "The statistical tests",
     "Trusted implementations; we do not write our own statistics",
     "All testing"],
    ["<b>matplotlib</b>", "Draws the figures",
     "Produces print-quality black-and-white output", "Reporting"],
    ["<b>pytest</b>", "Runs 47 automatic checks",
     "Catches it immediately if the test set or a safety rule changes",
     "Guarding the whole project"],
], widths=[3.4 * cm, 4.1 * cm, 5.0 * cm, 4.3 * cm])

note("Note on what we did NOT use. The requirements file mentions a graph "
     "database (Neo4j) and automatic causal-discovery libraries. Neither ended "
     "up being used. The map has only 13 links, so a plain JSON file is "
     "simpler, faster and easier for an examiner to read. And we chose a "
     "declared, published list of allowed links over automatic discovery "
     "precisely so that a human can argue with it.")

F.append(PageBreak())
# ===========================================================================
h1("Part 7. The Measurements, in Plain Words")
# ===========================================================================
p("There are two separate jobs, and we never mix their scores. <b>Task A</b> "
  "is naming the cause. <b>Task B</b> is building the chain. A method can be "
  "excellent at one and useless at the other, which is exactly what we found.")

h2("Scores for naming the cause (Task A)")
table([
    ["Score", "What it means in plain words", "High value means", "Why it matters here"],
    ["<b>acc@1</b>", "Out of 100 cases, how many did it name correctly",
     "Good at naming causes",
     "The main headline. But always compare it to 20%, the always-guess score"],
    ["<b>acc@3</b>",
     "How often the right cause was in its top three guesses",
     "Nearly right even when wrong",
     "Shows whether mistakes were close or wild"],
    ["<b>macro F1</b>",
     "The average score per cause, where a small cause counts as much as a big "
     "one",
     "Good at ALL causes, not just common ones",
     "<b>Essential.</b> Accuracy can look fine while one whole cause has "
     "collapsed to zero. This exposes it"],
], widths=[2.3 * cm, 5.4 * cm, 3.6 * cm, 5.5 * cm])

h2("Scores for building the chain (Task B)")
table([
    ["Score", "What it means in plain words", "High value means", "Why it matters here"],
    ["<b>path F1</b>",
     "How much the predicted chain overlaps the correct chain",
     "Right steps mentioned", "The main chain score"],
    ["<b>path F2</b>",
     "Same, but missing a step is counted as twice as bad as adding an extra "
     "one",
     "Few missing steps",
     "Missing a step may mean missing the thing to fix. An extra step is only "
     "untidy"],
    ["<b>exact match</b>", "Chain was perfectly right, every step, in order",
     "Perfect answers", "Strict. Any small error scores zero"],
    ["<b>directional accuracy</b>",
     "Of the steps it got right, were they in the correct order",
     "Understands what causes what",
     "Catches naming the right things in the wrong order. <b>But it can be "
     "cheated</b> — see the warning below"],
    ["<b>hop completeness</b>",
     "How many of the middle steps it actually found",
     "Full chain, not just the two ends",
     "<b>The honest one.</b> This is what catches the cheat"],
], widths=[2.6 * cm, 5.2 * cm, 3.5 * cm, 5.5 * cm])
note("<b>Important warning that a viva examiner may ask about.</b> Directional "
     "accuracy can be cheated by predicting very short chains. A two-step "
     "chain has only one pair to order, so getting the order right is almost "
     "free. Our statistical method scored 0.875 on ordering while finding only "
     "5% of the middle steps. That is why hop completeness must always be "
     "reported next to it. Never report ordering alone.")

h2("Scores for honesty and confidence")
table([
    ["Score", "What it means in plain words", "Good value", "Why it matters here"],
    ["<b>grounding rate</b>",
     "What fraction of the evidence it quoted actually exists",
     "1.000 (perfect)",
     "This is the anti-lying score. Ours was perfect in every run"],
    ["<b>invented nodes</b>", "How many times it made up a step name",
     "0", "Any number above zero means it is inventing vocabulary"],
    ["<b>ECE (calibration)</b>",
     "How well its stated confidence matches how often it is actually right",
     "<b>Low</b> is good (near 0)",
     "If it says 90% sure, it should be right 90% of the time. Needed before "
     "you can trust a confidence score"],
    ["<b>abstention rate</b>", "How often it refused to answer",
     "Depends on your needs",
     "Refusing is not automatically good. We measured that it costs 3.67 "
     "accuracy points"],
    ["<b>recall@10</b>",
     "How often the correct root cause was among the top 10 candidates found",
     "High (ours 0.910)",
     "A ceiling. The AI can never do better than what the search gave it"],
], widths=[2.6 * cm, 5.2 * cm, 3.1 * cm, 5.9 * cm])

h2("One more idea: the noise floor")
p("Because the AI gives slightly different answers each time it runs, we ran "
  "everything three times. The gap between the best and worst run was up to "
  "<b>4 percentage points</b>. So we refuse to claim any difference smaller "
  "than 4 points anywhere. If somebody shows you a 2-point improvement from a "
  "single run, that number may be nothing at all.")

F.append(PageBreak())
# ===========================================================================
h1("Part 8. The Experiments")
# ===========================================================================
p("<b>Twelve experiments were conducted</b> on exactly the same 200 locked "
  "test cases. Seven are different <i>methods</i>, numbered EXP-00 to EXP-06. "
  "Five are <i>ablations</i>, which means taking our own finished system and "
  "breaking one piece on purpose to find out whether that piece mattered.")
p("Every AI experiment was run <b>three times</b> (seeds 42, 43, 44) and we "
  "report the average. The experiments without AI are exactly repeatable, so "
  "they were run once.")
p("They are deliberately arranged as a <b>ladder</b>. Each step adds or "
  "removes exactly one thing compared with the step below it, so any change in "
  "the score can only be caused by that one thing.")
note("A note on how the next pages are organised. Each experiment gets its own "
     "page, headed by its code (EXP-00 to EXP-06, then the five ablations). "
     "ABL-02 and ABL-03 share one page, because they ask the same question "
     "— how deep must the search go — and only make sense read "
     "together. So twelve experiments appear across eleven pages.")
table([
    ["#", "Experiment", "Uses map?", "Uses AI?", "The one question it answers"],
    ["EXP-00", "Always guess the most common cause", "No", "No",
     "What is the score to beat?"],
    ["EXP-01", "AI with the raw record only", "No", "Yes",
     "What can AI do on its own?"],
    ["EXP-02", "AI plus 5 similar past cases", "No", "Yes",
     "Is simple similarity enough?"],
    ["EXP-03", "Pure statistics", "Yes", "No",
     "Do we need AI reasoning at all?"],
    ["EXP-04", "Statistics given the answer key's own numbers", "Yes", "No",
     "<b>A check, not a competitor:</b> what is the cheating ceiling?"],
    ["EXP-05", "Walk the map, pick the heaviest chain", "Yes", "No",
     "What does the map give us without AI?"],
    ["<b>EXP-06</b>", "<b>Our full system</b>", "Yes", "Yes",
     "<b>Does AI choosing beat mechanical choosing?</b>"],
    ["ABL-01", "Our system, search only 1 step", "Yes", "Yes",
     "Do we need multi-step search at all?"],
    ["ABL-02", "Our system, search only 2 steps", "Yes", "Yes",
     "How deep must we search?"],
    ["ABL-03", "Our system, search only 3 steps", "Yes", "Yes",
     "Is 3 enough?"],
    ["ABL-06", "Our system, all link strengths set to 1", "Yes", "Yes",
     "Did calculating the strengths help?"],
    ["ABL-07", "Our system, refusing switched off", "Yes", "Yes",
     "What does \"I don't know\" cost?"],
], widths=[1.7 * cm, 4.4 * cm, 1.5 * cm, 1.4 * cm, 7.8 * cm])

EXPS = [
 ("EXP-00", "Always Guess the Most Common Cause",
  "Whether a system with no intelligence at all can score well by luck.",
  "You cannot judge any number without knowing what zero effort looks like.",
  "Nothing — this is the starting point of the ladder.",
  "Count which cause is most common in the training data and output it for "
  "every single case.",
  "Nothing but the list of causes.",
  "The same cause, 200 times.",
  "acc@1, macro F1, path F1, hop completeness.",
  "<b>acc@1 20.00%</b>, macro F1 0.056, path F1 0.321, hop completeness 0.056, "
  "ordering 0.000.",
  "One in five cases is right by pure luck, because one cause really is that "
  "common. So <b>every later number must be compared with 20%, not with 0%</b>.",
  "It gives every other result a meaning. It is also free and instant.",
  "Any classification project should start here. It is one line of code and it "
  "stops you being impressed by a bad result.",
  "It explains nothing and helps nobody. Also notice path F1 is 0.321 even "
  "though it reasons not at all — so a decent chain score can be reached "
  "with zero thought. Ordering, though, is 0.000, which means ordering cannot "
  "be faked.",
  "The floor is higher than you would guess, and some chain scores are easier "
  "to fake than others.",
  "Now that we know the floor, we can ask the obvious question: what happens "
  "if we simply give the problem to an AI?"),

 ("EXP-01", "AI With the Raw Record Only",
  "Whether a modern AI can diagnose the cause from the shop record alone.",
  "This is what most people would try first, so it must be measured rather "
  "than assumed.",
  "Added an AI. Still no map, no examples, no help.",
  "Send the AI the hourly numbers, the store's normal figures, the weather and "
  "the promotion flags, and ask for a cause, a chain and a confidence. We "
  "<b>deliberately hid the six calculated numbers</b> from it, and wrote an "
  "automatic test to make sure they stayed hidden — otherwise it would be "
  "rebuilding our rule instead of reasoning.",
  "Raw record only.",
  "A cause, a chain, a confidence score, in a fixed format.",
  "All Task A and Task B scores, plus calibration.",
  "<b>acc@1 57.67% (± 2.08)</b>, macro F1 0.556, path F1 0.632, exact "
  "match 7.29%, ordering 0.708, hop 0.574, <b>ECE 0.269</b>.",
  "AI alone is much better than guessing (+37.67 points) but nowhere near good "
  "enough. And ECE 0.269 means its confidence is badly wrong — it is "
  "confidently mistaken, which is the dangerous kind of mistake.",
  "It proves AI adds real value with no setup at all. Across three runs it "
  "never broke a case that guessing got right, so the gain is pure addition.",
  "A quick first-pass triage tool when you have no time to build anything.",
  "Two serious weaknesses. Its accuracy <b>falls as chains get longer</b> "
  "(77.78% for short chains, 42.75% for long ones). And one entire cause "
  "collapses: for rain-driven cases it scored precision 0.889 but recall only "
  "<b>0.091</b> — it almost never says \"rain\", though it is usually "
  "right when it does.",
  "<b>Why rain failed is the most instructive thing here.</b> We showed the AI "
  "the actual rainfall in millimetres but never told it what is normal for "
  "that city. So it cannot tell whether 6mm is unusual. It sensibly stays "
  "quiet. The rule, by contrast, compares rainfall against that city's own "
  "90-day average. <b>Lesson: a raw number is useless without a baseline.</b>",
  "If the AI's problem is that it does not know what normal looks like, then "
  "showing it similar past cases should help. That is EXP-02."),

 ("EXP-02", "AI Plus Five Similar Past Cases",
  "Whether simply showing the AI similar past cases, with their known causes, "
  "is enough — no map, no ontology, no statistics.",
  "Because this is the cheapest possible improvement, and if it works well "
  "then our complicated map must justify itself against it, not against EXP-01.",
  "Added retrieval of 5 similar labelled cases. Everything else identical, "
  "including the same system prompt.",
  "Turn every case into 384 numbers using a small embedding model, find the 5 "
  "closest cases from a pool of 20,001, and paste them into the prompt with "
  "their known causes and chains. <b>Every test case was removed from that "
  "pool</b>, and the removal is checked automatically.",
  "Raw record + 5 similar solved cases.",
  "Same format as EXP-01.",
  "Same as EXP-01.",
  "<b>acc@1 75.67% (± 0.58)</b>, macro F1 0.754, path F1 0.770, <b>exact "
  "match 52.08%</b> (the highest in the whole study), ordering 0.698, hop "
  "0.727, ECE 0.116.",
  "A huge jump: <b>+18.00 points</b>, the single biggest gain from one change "
  "anywhere in the thesis. And it is now very stable (± 0.58 versus "
  "± 2.08).",
  "Cheap, needs no expert knowledge, and reaches three-quarters accuracy. "
  "Perfect honesty score and much better confidence than EXP-01.",
  "Any company could build this in a week. It is a genuinely strong option and "
  "we treat it as a real competitor, not a strawman.",
  "Two limits. First, <b>ordering did not improve at all</b> (0.708 to 0.698) "
  "— it copies chain shapes without understanding order. Second, the "
  "\"nothing explains it\" cause got <i>worse</i> (15 cases broken, 11 fixed).",
  "Two lessons. <b>The gain was almost entirely one cause:</b> rain accounts "
  "for +39 of the +54 net gain, with recall jumping from 0.091 to 0.682. The "
  "neighbours did not teach it what unusual rain is; they showed it what "
  "happened to other shops in similar rain. It swapped a statistic for an "
  "example. <b>And the residual cause got worse for a structural reason:</b> "
  "every retrieved neighbour arrives <i>carrying a cause</i>, so a method built "
  "on \"here is what similar cases looked like\" finds \"nothing explains this "
  "one\" very hard to conclude.",
  "Since ordering did not move, ordering is exactly what the causal map should "
  "fix. But first — do we even need AI? EXP-03 removes it entirely."),

 ("EXP-03", "Pure Statistics, No AI",
  "Whether plain statistics on the same quantities can beat an AI.",
  "If statistics win, the AI is unnecessary and the honest thing is to say so.",
  "Removed the AI completely. Kept the measured quantities.",
  "For each cause, measure how much more likely it becomes as each quantity "
  "rises, using cut-offs <b>learned from training data</b> (not the rule's own "
  "cut-offs), then pick the best-scoring cause.",
  "The six measured quantities.",
  "A cause and a very short chain.",
  "Same scores as everything else.",
  "<b>acc@1 91.00%</b> (the best of any fair method), macro F1 0.906, path F1 "
  "0.640, exact match <b>0.00%</b>, ordering 0.875, <b>hop completeness "
  "0.050</b>, ECE 0.094.",
  "This is the thesis's most uncomfortable and most interesting result. "
  "Statistics beat our full AI system at naming the cause by 12 points. "
  "<b>But look at hop completeness: 0.050.</b> It finds one middle step in "
  "twenty, and never once produced a complete chain. It outputs two-step "
  "stubs: the root and the symptom, with the mechanism missing.",
  "Extremely accurate at naming, free, instant, and completely explainable "
  "arithmetic.",
  "If a company only needs a label on a dashboard, this is the right choice "
  "and nothing else is needed. Honesty about that is part of good research.",
  "It explains nothing. For the feedback-loop cases, where the thing to fix is "
  "three steps upstream, it names the two ends and omits the leverage point "
  "entirely. Also, its ordering score of 0.875 is <b>fake</b> — a two-step "
  "chain has only one pair to order.",
  "Two big lessons. <b>Naming and explaining are separate skills</b>, and a "
  "method can be excellent at one and useless at the other. And <b>ordering "
  "alone is a cheatable metric</b>; without hop completeness beside it we would "
  "have reported that this method builds chains competently.",
  "A worry appears. EXP-03 uses the same quantities our labelling rule uses. "
  "Is it reasoning, or just rebuilding our rule? EXP-04 was built to answer "
  "exactly that."),

 ("EXP-04", "The Cheating Check (a diagnostic, not a competitor)",
  "How high a score you can get purely by rebuilding the labelling rule, with "
  "no reasoning whatsoever.",
  "Because our labels come from a rule, any method using the rule's quantities "
  "may be scoring well for a dishonest reason. Normally this is invisible. We "
  "made it visible.",
  "Identical to EXP-03 except for one thing: it is given <b>the labelling "
  "rule's own cut-off values</b> instead of learning its own.",
  "Change one setting — use the rule's thresholds — and re-run EXP-03.",
  "The six quantities, cut at the rule's own boundaries.",
  "A cause.",
  "Same scores, for comparison only.",
  "<b>acc@1 100.00%</b>, macro F1 1.000, ECE 0.001, <b>hop completeness 0.050</b>.",
  "100% is <b>arithmetic, not intelligence</b>. If you give a method the exact "
  "boundaries that created the answers, it recreates the answers. This is the "
  "ceiling of cheating.",
  "It lets us read EXP-03's 91% honestly. The gap from 91 to 100 is the gap "
  "between learning the rule and being handed it — so the gap from our "
  "79% to 91% is not obviously a gap in reasoning ability.",
  "<b>Any</b> research using rule-made labels can run this check. It is a "
  "contribution to research method that goes well beyond supply chains.",
  "It is not a real method and must never be reported as one. It is registered "
  "in the design as a diagnostic.",
  "Also notice: perfect naming still gives hop completeness of 0.050. "
  "<b>Perfect labels buy you no chain at all.</b> The two abilities are "
  "completely separate.",
  "So statistics are strong at naming but hollow at explaining. Does the "
  "causal map fix the explaining? EXP-05 tests the map with no AI."),

 ("EXP-05", "Walk the Map Mechanically, No AI",
  "What the causal map alone can do, with no intelligence choosing between "
  "options.",
  "To separate the map's contribution from the AI's. Without this we could not "
  "say which one deserves the credit.",
  "Added the full map and backwards search. Still no AI.",
  "Search backwards from the empty shelf and simply pick the chain with the "
  "highest combined strength. Pure arithmetic.",
  "The map and the case's evidence.",
  "A complete chain with a root cause.",
  "Same scores, plus a special one: accuracy on cases where the top two chains "
  "are nearly tied.",
  "acc@1 65.00%, macro F1 0.662, path F1 0.748, exact match 17.19%, "
  "<b>ordering 0.953 (the best in the entire study)</b>, hop completeness "
  "0.744, ECE 0.170. <b>On near-tied cases: 2 cases, 0% correct.</b>",
  "The map is <b>excellent at structure and poor at choosing</b>. It gets the "
  "order of causes almost perfectly right, because every link was built with "
  "time direction enforced. But it cannot tell which of several possible "
  "causes applies to <i>this</i> case.",
  "It proves the map, not the AI, is what produces well-ordered chains. It is "
  "also completely free and instant.",
  "A fast first-pass filter, or a system for a company that cannot use AI for "
  "policy reasons.",
  "Its choosing is weak. For rain-driven cases recall is only <b>0.182</b>. "
  "The reason is simple arithmetic: the three links into \"demand surge\" have "
  "strengths 1.119 (rain), 1.153 (promotion) and 1.363 (holiday). Those are "
  "averages over thousands of cases. So the map will <i>always</i> choose "
  "holiday over rain when both are possible, no matter what the weather "
  "actually was that day.",
  "<b>Average strengths cannot judge an individual case.</b> And the near-tie "
  "result shows the gap precisely: when two chains are nearly equal, this "
  "method has nothing left to decide with, and got 0 out of 2 right.",
  "Now the key experiment of the whole thesis. If we keep this exact search "
  "and let an AI choose among the candidates instead of taking the heaviest, "
  "what happens? That is EXP-06."),

 ("EXP-06", "Our Full System — Map Plus AI Choosing",
  "Whether an AI choosing between retrieved chains beats picking the heaviest "
  "one.",
  "This is the thesis's central claim, and it is the cleanest test in the "
  "study.",
  "Added the AI's judgement. <b>The search is byte-for-byte identical to "
  "EXP-05</b> — same map, same candidates, same order, same near-ties. So "
  "any difference can only be caused by the choosing.",
  "Show the AI four things: the case's evidence, which steps are active, the "
  "candidate chains with their strengths, and the table of evidence codes it "
  "may quote. Tell it two things explicitly — that strengths are "
  "population averages and say nothing about this case, and that timing still "
  "reveals cause. Let it refuse.",
  "Evidence + active steps + candidate chains + quotable evidence table.",
  "A chosen chain, an explanation quoting evidence codes, a flag saying "
  "whether it overruled the top-ranked chain, a confidence, or a refusal.",
  "Everything, including honesty and confidence scores.",
  "<b>acc@1 79.00% (± 2.00)</b>, macro F1 0.793, <b>path F1 0.819</b>, "
  "exact match 40.10%, ordering 0.901, hop 0.726, <b>ECE 0.028 (best in the "
  "study)</b>, <b>grounding 1.000, invented steps 0</b> across 300 runs, 7 "
  "refusals. <b>On near-tied cases: 40 cases, 82.5% correct.</b>",
  "Against the identical map with no AI: <b>+14.00 points</b>, true in all "
  "three runs. The near-tie numbers show exactly why: where the map cannot "
  "decide, the AI is right 82.5% of the time and the map is right 0%.",
  "It produces chains you can check, in correct order, with every claim "
  "verified, and it knows when to be unsure. Rain recall rose from the map's "
  "0.182 to <b>0.742</b> — the AI reads the actual rainfall for this case "
  "and breaks a tie the map cannot.",
  "Routing real cases to the right team with a reason the team can inspect and "
  "argue with.",
  "It loses to statistics at naming the cause (79 vs 91). It has one weak "
  "cause: chronic understock, F1 only 0.429. And it is slow (21 seconds per "
  "case) and costs money, while EXP-03 and EXP-05 are free and instant.",
  "<b>The weak cause turned out not to be a reasoning failure at all.</b> All "
  "7 refusals were cases where the search found no chain, and all 7 were "
  "chronic understock. So the problem is in the map, not the AI. Also: 74% of "
  "its mistakes are structural (no chain found, or the hard residual cause) and "
  "only 21% are ordinary confusions — against 68% ordinary confusions for "
  "EXP-01. It rarely mistakes one clear cause for another.",
  "We now have a working system, but we do not know which of its parts matter. "
  "The next five experiments break one piece at a time."),

 ("ABL-01", "Search Only One Step",
  "Whether multi-step searching is necessary at all.",
  "The entire thesis is built on multi-hop reasoning. If one step works just "
  "as well, the central idea is wrong and we must say so.",
  "Changed one number: maximum search depth from 5 to 1.",
  "One line in a configuration file, then re-run three times.",
  "Same as EXP-06.",
  "Same format.",
  "Same scores, plus how many cases found no chain at all.",
  "<b>acc@1 38.67% (± 1.53)</b>, path F1 0.575, <b>exact match 0.00%</b>, "
  "hop completeness 0.260.",
  "A collapse of <b>40.33 points</b> — by far the biggest effect in the "
  "study, and the only ablation that is clearly significant.",
  "It proves multi-hop reasoning is genuinely necessary, not just a nice idea. "
  "This is the thesis's strongest and most robust claim.",
  "It tells anyone building such a system that shortcuts here will destroy it.",
  "None really — its purpose is to fail.",
  "<b>The reason is beautiful and worth remembering.</b> It is not that short "
  "searches find worse chains. It is that <b>half the causes become "
  "impossible to reach</b>. Demand causes have a direct link to the empty "
  "shelf. Supply causes only reach it through an in-between step, so they need "
  "at least two. The result: 65% of failed-delivery cases and 46% of "
  "late-delivery cases found <i>no chain at all</i>, and late delivery fell "
  "from F1 1.000 to F1 <b>0.000</b>. Not harder — unreachable. <b>This "
  "argument follows from the shape of the map, so it does not depend on the "
  "AI, the prompt, or even our labels.</b>",
  "One step is far too few. But is five actually needed, or would fewer do? "
  "ABL-02 and ABL-03 find the answer."),

 ("ABL-02 and ABL-03", "Search Two Steps, Then Three",
  "How deep the search really needs to go.",
  "Deeper search costs time. If three steps work as well as five, we should "
  "recommend three.",
  "Depth set to 2, then to 3.",
  "One configuration number each, three runs each.",
  "Same as EXP-06.",
  "Same format.",
  "Same scores.",
  "<b>Two steps: acc@1 72.33% (± 2.31)</b>, path F1 0.781, exact 19.27%, "
  "hop 0.659.<br/><b>Three steps: acc@1 76.67% (± 3.21)</b>, path F1 "
  "0.816, <b>exact 42.19%</b>, hop 0.712.",
  "Three steps is <b>as good as five on every measure</b>, and actually "
  "slightly better on exact match (42.19% vs 40.10%). Two steps is probably a "
  "little worse than three.",
  "We can recommend a cheaper setting with confidence: <b>three steps is the "
  "right operating point</b>.",
  "Directly useful to anyone implementing this — it saves search effort "
  "for no loss.",
  "A caveat we must state: the correct chains go up to six steps long. So "
  "three-step search matching five-step search means the system is reaching "
  "those cases by a shorter route than the official chain, not that depth is "
  "irrelevant to the real-world phenomenon.",
  "Performance <b>saturates</b>. More is not always better, and you only "
  "discover where it stops by testing.",
  "Depth matters but saturates. What about the statistics we spent so much "
  "effort calculating for the map? ABL-06 tests those."),

 ("ABL-06", "Throw Away All the Calculated Strengths",
  "Whether all the statistical work on link strengths actually improved "
  "anything.",
  "We did a lot of work here: conditional lift, Fisher tests, multiple-testing "
  "correction. We should check it paid off.",
  "Every link strength replaced with the number 1, so all links are equal.",
  "One flag in the configuration, three runs.",
  "Same as EXP-06.",
  "Same format.",
  "Same scores.",
  "<b>acc@1 79.00% (± 1.00)</b> — identical to the full system. "
  "<b>A difference of exactly 0.00 points.</b> Path F1 0.810, hop 0.698, "
  "ordering 0.828.",
  "The statistical weighting contributes <b>nothing measurable</b> to naming "
  "the cause. It was also the most stable run of all (± 1.00).",
  "Honestly reporting this is itself the benefit. Anyone building this can skip "
  "an expensive component.",
  "It simplifies any future implementation considerably.",
  "A small loss appears in the chain scores (ordering 0.901 to 0.828), so the "
  "honest statement is: nothing for naming, a little for ordering, neither "
  "significant.",
  "<b>Why this happened is the interesting part, and it is not a failure of "
  "the statistics.</b> The map has only 13 links and the allowed-links list "
  "already removes nonsense, so after filtering for the case there are hardly "
  "any competing chains left for strengths to choose between. And where "
  "competition does remain, <b>the AI does the choosing</b> — exactly as "
  "its prompt instructs. The strengths still justify <i>which links exist at "
  "all</i>, which is what makes the map defensible rather than hand-drawn. "
  "They just do not help rank chains.",
  "One component down. One left: what does letting the system refuse actually "
  "cost? ABL-07."),

 ("ABL-07", "Switch Off \"I Don't Know\"",
  "What the ability to refuse costs in accuracy.",
  "Refusing is usually presented as obviously good. We wanted the price.",
  "Refusal disabled; cases with no chain fall back to plain AI reasoning.",
  "A flag plus a fallback route, three runs.",
  "Same as EXP-06.",
  "Same format, but never refuses.",
  "Same scores.",
  "<b>acc@1 82.67% (± 3.06)</b> — <b>3.67 points HIGHER</b> than our "
  "own full system. Path F1 0.822, exact 42.71%, ECE 0.060.",
  "Forcing an answer <b>improves</b> accuracy. So refusing is a cost, not a "
  "free benefit.",
  "It gives a company a clear, costed choice instead of a slogan.",
  "This is the clearest engineering recommendation in the thesis: a hybrid that "
  "falls back to plain AI when no chain is found scores 82.67% and fixes the "
  "worst cause.",
  "You lose the ability to flag uncertain cases to a human, confidence quality "
  "gets worse (ECE 0.028 to 0.060), and results become less stable "
  "(± 2.00 to ± 3.06).",
  "<b>It diagnosed our worst cause for us.</b> All 7 refusals were chronic "
  "understock cases where the search found nothing. Falling back answers 4 of "
  "those 7 correctly and doubles that cause's recall. So the weakness was in "
  "the map, not the reasoning — and it is fixable.",
  "All twelve experiments are done. Now the real test: run the headline "
  "comparison on the 100 cases we locked away at the start and never looked at."),
]

LBL = ["What was tested", "Why this experiment was conducted",
       "What changed compared with the previous step", "How it was implemented",
       "Input given", "Output produced", "Metrics used", "Result observed",
       "What the result means in simple words", "Main benefit",
       "Where this approach is useful", "Limitation or disadvantage",
       "What we learned", "Why the next experiment was needed"]

for i, e in enumerate(EXPS, 1):
    F.append(PageBreak() if i > 1 else Spacer(1, 2))
    h2(f"{e[0]} — {e[1]}")
    bul([f"<b>{LBL[j]}:</b> {e[2 + j]}" for j in range(len(LBL))])

F.append(PageBreak())
# ===========================================================================
h1("Part 9. The Comparison Story")
# ===========================================================================
p("Now put all twelve side by side. The important thing is not which number "
  "is biggest. It is <i>why</i> the numbers differ.")
table([
    ["Method", "Naming (acc@1)", "Chain (path F1)", "Middle steps (hop)",
     "Honesty", "Confidence (ECE)"],
    ["EXP-00 guess", "20.00%", "0.321", "0.056", "—", "0.066"],
    ["EXP-01 AI alone", "57.67%", "0.632", "0.574", "perfect", "0.269"],
    ["EXP-02 similar cases", "75.67%", "0.770", "0.727", "perfect", "0.116"],
    ["EXP-03 statistics", "<b>91.00%</b>", "0.640", "<b>0.050</b>", "—",
     "0.094"],
    ["EXP-04 cheating check", "<i>100.00%</i>", "<i>0.673</i>", "<i>0.050</i>",
     "—", "<i>0.001</i>"],
    ["EXP-05 map alone", "65.00%", "0.748", "0.744", "—", "0.170"],
    ["<b>EXP-06 our system</b>", "<b>79.00%</b>", "<b>0.819</b>", "<b>0.726</b>",
     "<b>perfect</b>", "<b>0.028</b>"],
    ["ABL-01 one step only", "38.67%", "0.575", "0.260", "perfect", "0.324"],
    ["ABL-03 three steps", "76.67%", "0.816", "0.712", "perfect", "0.050"],
    ["ABL-06 no strengths", "79.00%", "0.810", "0.698", "perfect", "0.068"],
    ["ABL-07 no refusing", "<b>82.67%</b>", "0.822", "0.721", "perfect", "0.060"],
], widths=[4.1 * cm, 2.5 * cm, 2.4 * cm, 2.6 * cm, 2.1 * cm, 2.6 * cm])

h2("Reading the table properly: four things are going on")
h3("1. Look at EXP-03 and EXP-06 next to each other")
p("EXP-03 wins naming by 12 points and scores <b>0.050</b> on middle steps. "
  "EXP-06 scores <b>0.726</b> — fourteen times more. These two numbers in "
  "the same table are the thesis's central finding. <b>Naming and explaining "
  "are different abilities.</b> The cause is methodological: EXP-03 fits "
  "numbers directly to an outcome and never models a route at all, while "
  "EXP-06 must build a path through a map before it can answer.")

h3("2. The AI's contribution is visible only by comparing EXP-05 and EXP-06")
p("EXP-05 65.00%, EXP-06 79.00%. Same map, same candidates, same order. The "
  "only difference is who chooses. The near-tie numbers show the mechanism "
  "exactly: on the 40 cases where the two best chains are almost equal in "
  "strength, EXP-06 is right 82.5% of the time and EXP-05 is right 0%. "
  "<b>Average strengths cannot judge one case; reading the case can.</b>")

h3("3. EXP-02 and EXP-06 look almost tied and are not remotely alike")
p("75.67% and 79.00% — and on the locked-away cases, exactly tied at "
  "76.00% each. But split by how long the chain is:")
table([
    ["Chain length", "Cases", "EXP-06 ours", "EXP-02 similar cases", "Difference"],
    ["Short (1–2 steps)", "39", "74.36%", "<b>82.05%</b>", "−7.69"],
    ["Medium (3 steps)", "17", "35.29%", "<b>58.82%</b>", "−23.53"],
    ["<b>Long (4–6 steps)</b>", "44", "<b>93.18%</b>", "77.27%",
     "<b>+15.91</b>"],
], widths=[4.0 * cm, 1.9 * cm, 3.2 * cm, 4.0 * cm, 3.1 * cm])
p("<b>They are tied overall and very different inside every group.</b> Our "
  "system wins long chains by 16 points and loses short ones. That is exactly "
  "the pattern a multi-step method should show, and it is far more useful to a "
  "company than the tie: <b>choose the method by how deep the problem is, not "
  "once for everything.</b>")

h3("4. Two of our own pieces do nothing, and one is actively costly")
p("ABL-06 proves the link strengths add 0.00 points. ABL-03 proves depth past "
  "three steps adds nothing. ABL-07 proves refusing <i>costs</i> 3.67 points. "
  "We reported all three.")

h2("The statistics behind the comparisons")
p("We did not just compare numbers. Because every method saw identical cases, "
  "we used paired tests, and we asked the \"do any of these differ?\" question "
  "before comparing any pair.")
table([
    ["Comparison", "Difference", "Verdict"],
    ["EXP-01 beats guessing", "+37.67 points", "<b>Significant</b>"],
    ["EXP-02 beats EXP-01", "+18.00 points", "<b>Significant</b>"],
    ["<b>EXP-06 beats EXP-05</b>", "<b>+14.00 points</b>",
     "<b>Significant — the thesis's main claim</b>"],
    ["EXP-06 vs EXP-02", "+3.33 points", "Not significant (and 0.00 on locked "
     "cases)"],
    ["EXP-06 vs EXP-03", "−12.00 points",
     "<b>Disputed</b> — significant under 2 of 3 fair ways of combining "
     "the three runs"],
], widths=[5.4 * cm, 3.4 * cm, 7.4 * cm])
note("That last row deserves respect. Three different fair methods exist for "
     "combining three runs into one answer, and they disagree here. An earlier "
     "version of our analysis reported only the one method that made the "
     "unfavourable result disappear. We corrected it to report all three and "
     "label the result \"disputed\". Choosing the method that flatters you is "
     "exactly what statistical discipline exists to prevent.")
p("We also ran an overall test across all six main methods (Cochran's Q = "
  "160.15, essentially impossible by chance) and a ranking test on chain "
  "quality. <b>Our system ranked first of six on chain quality in all three "
  "runs</b>, and its lead over the statistical method was large enough to be "
  "significant even after controlling for all 15 possible comparisons at once.")

h2("The final test: the 100 cases we never looked at")
table([
    ["What we measured", "Development 100", "Locked-away 100"],
    ["Naming, ours vs similar cases", "+3.33 (not significant)",
     "<b>+0.00</b> — 13 fixed, 13 broken, exactly tied"],
    ["Chain quality (path F1)", "+0.044 (not significant)",
     "<b>+0.109, significant</b>"],
    ["Ordering", "+0.172", "<b>+0.361 — we reached 1.000, perfect</b>"],
    ["Middle steps", "0.726 vs 0.727 (tied)", "<b>0.821 vs 0.711</b>"],
], widths=[5.0 * cm, 5.0 * cm, 6.2 * cm])
p("<b>Read this carefully, because it is the most honest page in the thesis.</b> "
  "Our advantage at naming causes vanished completely, so we withdrew that "
  "claim. Our advantage at building chains roughly <i>doubled</i>, on data "
  "nothing was ever tuned for, with all four chain measures moving the same "
  "way at once.")
p("<b>Effects that get stronger on data you never looked at are real.</b> If "
  "our chain advantage had come from quietly fitting the first 100 cases, it "
  "would have shrunk here. It did the opposite.")

F.append(PageBreak())
# ===========================================================================
h1("Part 10. What We Finally Learned From the Research")
# ===========================================================================
h2("The things the evidence clearly supports")
bul([
    "<b>Multi-step reasoning is genuinely necessary.</b> Cutting to one step "
    "costs 40.33 points, because half the causes become impossible to reach. "
    "This follows from the shape of the map, so it does not depend on the AI "
    "or even on our labels. It is our most solid finding.",
    "<b>Three steps is enough.</b> Five adds nothing on any measure.",
    "<b>AI choosing beats mechanical choosing by 14 points</b> on identical "
    "search, true in all three runs, and we can show the mechanism: 82.5% "
    "versus 0% on near-tied cases.",
    "<b>Our system builds better chains than anything else tested</b>, "
    "confirmed on data nothing was tuned for, with perfect causal ordering.",
    "<b>The AI never fabricated evidence</b> — zero bad citations, zero "
    "invented steps, across 300 runs.",
    "<b>No explanation step was decorative.</b> Of 100 steps tested by deleting "
    "them, 0% made no difference.",
    "<b>Our confidence scores are the most trustworthy in the study</b>, and "
    "good enough to decide which cases to automate."])

h2("The things the evidence does NOT support, and we say so")
bul([
    "<b>We do not name causes more accurately than plain statistics.</b> We "
    "lose by 12 points.",
    "<b>We do not beat cheap similarity retrieval at naming causes.</b> Exactly "
    "tied on the locked-away cases. Claim withdrawn.",
    "<b>Two of our own components do nothing measurable</b> — the link "
    "strengths, and depth beyond three steps.",
    "<b>Letting the system refuse costs accuracy</b>, and the better "
    "engineering choice is a hybrid we did not originally propose.",
    "<b>We cannot claim this works with other AI models.</b> We tested one."])

h2("The single most important lesson")
p("Two abilities that everyone assumes come together are actually almost "
  "unrelated: <b>naming the cause</b> and <b>explaining the route</b>. One "
  "method reached 91% naming with 5% of the route. Another reached 79% naming "
  "with 82% of the route on held-out data.")
p("So the real conclusion is not \"our system is best\". It is: <b>a system can "
  "name the cause accurately and explain nothing, or explain faithfully and "
  "name the cause no better than something cheap — and which one you need "
  "depends on whether the answer is going into a report or into somebody's "
  "hands.</b>")

# ===========================================================================
h1("Part 11. Real-World Usefulness")
# ===========================================================================
h2("For supermarket and retail companies")
bul([
    "<b>Automatic routing of problems to the right team.</b> A chain ending in "
    "\"delivery failed\" goes to logistics; one ending in \"forecast too low\" "
    "goes to demand planning. A label alone cannot do this.",
    "<b>Partial automation that is safe.</b> Let the system answer the 40% of "
    "cases it is confident about at 92–98% accuracy, and send the rest to "
    "a person. We measured this, so a company can plan staffing around it.",
    "<b>Finding the hidden loop.</b> The feedback pattern — empty shelf "
    "hides demand, hidden demand causes the next empty shelf — appears in "
    "11,303 cases. Companies lose money to this for months without naming it.",
    "<b>A labelled history of their own failures</b>, free, from records they "
    "already have."])

h2("For researchers")
bul([
    "A <b>reproducible test set</b> from public data, so results can finally be "
    "compared between studies.",
    "The <b>cheating check</b> — usable in any field where labels come "
    "from a rule.",
    "The <b>step-deletion test</b> for explanations — needs no human "
    "raters and no AI calls.",
    "A <b>reporting standard</b>: measure your AI's run-to-run noise and refuse "
    "to claim differences smaller than it."])

h2("For anyone building AI systems, in any field")
bul([
    "<b>Make the AI quote its evidence and check every quote.</b> It turns "
    "trust from an opinion into a number.",
    "<b>Give the AI a narrow job.</b> Ours never discovers causes; it only "
    "chooses among candidates it was given. That is why it never fabricated "
    "anything.",
    "<b>Check the answer is reachable before you write prompts.</b> Our first "
    "check scored 0.730, revealed a real mistake in the map, and after fixing "
    "it scored 0.910. Prompt engineering could never have found that.",
    "<b>Lock away part of your test data and believe it when it disagrees with "
    "you.</b>"])

h2("Industries beyond retail")
p("The method transfers to any domain where a failure is recorded in detail, "
  "its cause is not, and <b>the timing of the failure carries information "
  "about the cause</b>. Hospital equipment failures, factory machine stoppages, "
  "network outages, and delivery delays all have this shape.")

F.append(PageBreak())
# ===========================================================================
h1("Part 12. Strengths, Weaknesses, and Challenges")
# ===========================================================================
h2("12.1 Major strengths")
bul([
    "<b>It solved its own measurement problem.</b> 310,339 labelled cases from "
    "a rule anyone can check, where hand labelling would have given a few "
    "hundred.",
    "<b>Every claim is verifiable.</b> Perfect grounding across 300 runs.",
    "<b>Clean experimental design.</b> Each experiment differs from its "
    "neighbour by exactly one thing, so differences have one possible cause.",
    "<b>Proper statistics.</b> Paired tests, overall tests before pairwise "
    "ones, correction for multiple claims, and a measured noise floor.",
    "<b>A reserved test half</b>, opened once, with the development claim "
    "withdrawn when the two disagreed.",
    "<b>Honest about its own failures</b>, including two useless components and "
    "a headline comparison it loses.",
    "<b>Cheap.</b> The entire study cost $1.27 in AI calls."])

h2("12.2 Major weaknesses and limitations")
bul([
    "<b>The labels have not been checked against a human expert.</b> The "
    "instrument is built but the study is not run (ethics approval is still "
    "pending). Until then, naming scores measure rebuilding our rule, not "
    "reasoning. <b>This is the biggest weakness and you should say so "
    "yourself in the viva.</b>",
    "<b>Correct chains are only four templates.</b> So naming the cause almost "
    "gives you the chain. We measured this dependence rather than ignoring it, "
    "and narrowed the claim accordingly.",
    "<b>Only 200 test cases</b>, and chain scores rest on 64 and 61. A larger "
    "set was designed and left unrun because of the AI budget.",
    "<b>One AI model, one provider.</b> No claim about other models.",
    "<b>Confidence is self-reported</b> by the AI, not learned, and takes only "
    "7 to 11 different values.",
    "<b>The refusal test is incomplete</b> — the test set contains no "
    "genuinely unclear cases, so refusal precision is zero by definition.",
    "<b>One dataset, one country, one shop format, 90 days.</b>",
    "<b>These are not proven causes.</b> We constrain by time direction and a "
    "declared list, which removes a lot of nonsense, but we never ran an "
    "experiment on a real shop. Always say \"constrained association\", not "
    "\"proven cause\"."])

h2("12.3 Challenges faced during implementation")
bul([
    "<b>The AI service limit was far smaller than documented.</b> The real "
    "limit was 8,000 tokens per minute shared across the whole account — "
    "under three calls a minute. Runs had to be split across many keys and took "
    "hours instead of minutes.",
    "<b>A retry loop that could never win.</b> When the service said \"wait 20 "
    "seconds\", our code waited 2, then 4, then 8, then gave up. Perfectly good "
    "cases were recorded as permanent failures. Fixed by reading the number the "
    "service was already telling us.",
    "<b>An experiment that tested nothing.</b> The \"switch off refusing\" test "
    "changed a setting the affected cases never reached. It ran successfully "
    "and would have reported the wrong conclusion.",
    "<b>Settings that no code read.</b> Four configuration options existed with "
    "nothing reading them. Those experiments would have completed and reported "
    "the unmodified system as the modified one.",
    "<b>A data leak in the transfer test.</b> The code learned its cut-offs "
    "before holding out the test cities, so the transfer results would have "
    "been too optimistic.",
    "<b>Our best result was wrong.</b> The headline was 85%. The random seed "
    "was never reaching the AI, so it was one uncontrolled roll of the dice. "
    "Re-run properly: <b>79%</b>."])
note("Every one of these produced a <i>believable but wrong</i> result rather "
     "than an obvious crash. That is the dangerous kind of bug, and it is why "
     "the project has 47 automatic checks and a rule that a configuration "
     "cannot declare a setting no code reads.")

h2("12.4 Important coding decisions")
bul([
    "<b>Define abnormal relative to the item itself</b>, not the company "
    "average. Without this, 44.3% of data is \"broken\".",
    "<b>Include 20,000 normal days</b> when building the map, so there is "
    "something to compare failures against.",
    "<b>Learn the map's cut-offs from data, never reuse the rule's.</b> This is "
    "what stops the project being circular.",
    "<b>Record a bad citation as a wrong answer, never as a crash.</b> If it "
    "crashed, fabrication would never reach a results table.",
    "<b>Keep the one link we could not measure, at a neutral value, labelled "
    "\"structural\".</b> Deleting it would lose the feedback loop; inventing a "
    "number would be dishonest.",
    "<b>Keep the broken runs</b> in an archive folder with descriptive names, "
    "rather than deleting them.",
    "<b>Refuse to score fewer than 100 usable cases.</b> This guard is what "
    "caught a run that was quietly stopping early."])

h2("12.5 Important research decisions")
bul([
    "<b>Freeze all thresholds before running any AI</b>, with a date and a "
    "written reason.",
    "<b>Promise in advance to report a bad result without tuning.</b> This was "
    "tested — we lose to statistics — and kept.",
    "<b>Decide which claims are the main ones before seeing any result.</b> "
    "Fixed in code so a claim cannot be reclassified after its result is known.",
    "<b>Lock away 100 of the 200 test cases.</b>",
    "<b>Register EXP-04 as a check, never as a competitor.</b>",
    "<b>Report all three ways of combining three runs</b>, and mark the result "
    "\"disputed\" when they disagree."])

F.append(PageBreak())
# ===========================================================================
h1("Part 13. Why These Methods, What Else Was Possible, and Future Work")
# ===========================================================================
h2("13.1 Why we chose what we chose")
table([
    ["Choice", "Why", "What we gave up"],
    ["A hand-declared list of allowed links",
     "A human can read it and argue with it. Published and auditable",
     "It cannot discover a link we did not think of"],
    ["Conditional lift instead of fancier causal methods",
     "Simple, explainable, and supports a confidence range",
     "Weaker theoretical guarantees"],
    ["A small open AI model",
     "We needed 26 runs on almost no budget",
     "A bigger model might score better — untested"],
    ["Beam search instead of all possible paths",
     "Checking every path would be far too slow",
     "Could in theory miss a good path"],
    ["A plain JSON file instead of a graph database",
     "Only 13 links. Simpler, faster, and an examiner can read it",
     "Would not scale to a very large map"],
    ["Three runs per experiment",
     "Enough to measure the noise floor within the AI budget",
     "More runs would give tighter numbers"],
], widths=[4.6 * cm, 6.4 * cm, 5.8 * cm])

h2("13.2 What alternatives existed")
bul([
    "<b>Automatic causal discovery</b> instead of a declared list. Rejected "
    "because we wanted a human-arguable prior, and because 90 days of data "
    "would not reliably support it.",
    "<b>Training a classifier</b> instead of using an AI. This is essentially "
    "what EXP-03 is, and it wins at naming — but produces no chain.",
    "<b>Fine-tuning the AI</b> on our labels. Rejected deliberately: it would "
    "teach the AI our rule, making the circularity problem worse, not better.",
    "<b>A graph neural network.</b> Would need far more data and would not "
    "produce a readable explanation.",
    "<b>Paying annotators</b> for a few hundred cases. We built the rule "
    "instead and kept annotation as a validation step — which is the "
    "right order, but means the validation is still outstanding."])

h2("13.3 What should be improved in future work")
bul([
    "<b>Run the human annotation study.</b> Highest value by far. It is the "
    "only thing that can settle whether statistics genuinely reason better or "
    "are just rebuilding our rule.",
    "<b>Get humans to annotate chains too</b>, so chain quality becomes "
    "independent of naming. The annotation sheet already has the column.",
    "<b>Build the hybrid properly</b> — fall back to plain AI when no "
    "chain is found. 82.67% instead of 79.00%, and the worst cause fixed.",
    "<b>Use three-step search</b> as the standard setting.",
    "<b>Either drop the link strengths or limit the claim</b> to deciding which "
    "links exist, which is what they actually do.",
    "<b>Fix the chronic-understock gap in the map</b>, not the prompt. Its root "
    "is not being retrieved, so no prompt can help.",
    "<b>Test a bigger AI model.</b> Already implemented, not yet run. It would "
    "show whether our naming gap is about the model or the design.",
    "<b>Run the transfer tests</b> (different cities, different weeks) and "
    "report them descriptively, as the plan already promised.",
    "<b>Run the unclear-cases test set</b> so refusal scores become meaningful.",
    "<b>Fix the confidence threshold in advance</b> on separate data. We chose "
    "0.90 after seeing the curve, and we say so."])

F.append(PageBreak())
# ===========================================================================
h1("Part 14. Before Your Viva: What to Remember")
# ===========================================================================
h2("The six sentences that carry the whole thesis")
bul([
    "<b>1.</b> Dashboards say a shelf was empty; they never say why, and why is "
    "the only actionable part.",
    "<b>2.</b> Nobody writes down the cause, so we derived it — the hour a "
    "stockout begins tells you whether customers emptied the shelf or a "
    "delivery failed.",
    "<b>3.</b> One label is not enough, because the thing to fix is often three "
    "steps upstream of the symptom.",
    "<b>4.</b> So we built a map of causes, searched it backwards, and let an "
    "AI choose among the candidates — never discover them.",
    "<b>5.</b> That choosing is worth 14 points over choosing mechanically, and "
    "the AI never once cited evidence that did not exist.",
    "<b>6.</b> But plain statistics beat us at naming the cause, and we report "
    "that — because naming and explaining turn out to be different "
    "abilities."])

h2("Numbers worth memorising")
table([
    ["Number", "What it is"],
    ["<b>20%</b>", "The floor — always guessing the most common cause"],
    ["<b>4.5 million / 310,339 / 200</b>",
     "Raw rows / labelled cases / locked test cases"],
    ["<b>bfeb38a57954b3db</b>", "The test set's fingerprint"],
    ["<b>13 links, 12 step types</b>", "The size of the causal map"],
    ["<b>0.910</b>", "How often the right cause is reachable (was 0.730)"],
    ["<b>79.00% ± 2.00</b>", "Our system's naming score"],
    ["<b>+14.00 points</b>", "AI choosing versus mechanical choosing"],
    ["<b>91.00% vs 0.050</b>",
     "Statistics: best at naming, almost no middle steps"],
    ["<b>100%</b>", "The cheating ceiling (EXP-04)"],
    ["<b>−40.33 points</b>", "Cost of searching only one step"],
    ["<b>0.00 points</b>", "What the link strengths contributed"],
    ["<b>+3.67 points</b>", "What switching off refusal gained"],
    ["<b>1.000 / 0 / 0</b>", "Grounding / bad citations / invented steps"],
    ["<b>85% / 15% / 0%</b>",
     "Explanation steps that were critical / reroutable / useless"],
    ["<b>4 percentage points</b>", "The noise floor — never claim less"],
    ["<b>+0.00 and +0.109</b>",
     "Locked-away result: naming tied, chains doubled"],
], widths=[4.4 * cm, 12.4 * cm])

h2("Three traps examiners set, and how to answer")
p("<b>Trap 1: \"Your labels come from a rule, so isn't this circular?\"</b> "
  "Do not get defensive. Say: <i>yes, partly, and we measured exactly how much. "
  "EXP-04 shows the cheating ceiling is 100%. We stopped our own system "
  "cheating by making it learn different cut-offs. And the human check that "
  "would settle it is built but not yet run — that is our biggest open "
  "weakness.</i>")
p("<b>Trap 2: \"Statistics beat you. Why is your method worth anything?\"</b> "
  "Say: <i>they beat us at naming by 12 points and produce hop completeness of "
  "0.050 — two-step stubs with no mechanism. We produce 0.821 on held-out "
  "data with perfect ordering. For a dashboard, use statistics. For routing a "
  "case to a team with a reason they can check, ours is the only one that "
  "works.</i>")
p("<b>Trap 3: \"Two of your own components do nothing. Isn't that a "
  "failure?\"</b> Say: <i>it is a finding, and we pre-committed to report it "
  "either way. It is also explainable — with only 13 links and an allowed-"
  "links filter, there are hardly any competing chains for strengths to choose "
  "between, and where there are, the AI does the choosing. The strengths still "
  "justify which links exist.</i>")

F.append(PageBreak())
# ===========================================================================
h1("Part 15. Twenty Likely Viva Questions, With Simple Answers")
# ===========================================================================
QA = [
 ("1. In one sentence, what did you build?",
  "A system that takes an empty shelf and returns the chain of causes behind "
  "it, where every claim quotes evidence a computer can verify, and the system "
  "can say \"I don't know\"."),
 ("2. Why did you not just train a classifier?",
  "We did — that is EXP-03, and it beats us at naming the cause by 12 "
  "points. But it produces hop completeness of 0.050, which means almost no "
  "chain. A label does not tell a planner which process to fix."),
 ("3. Where did your ground truth come from?",
  "From the data. Stockout onset hour is bimodal — 7.8% at opening, 28.5% "
  "in the late afternoon. A shelf empty at opening cannot have been emptied by "
  "customers. That plus five other measured numbers gives six causes over "
  "310,339 cases."),
 ("4. Isn't deriving labels from a rule circular?",
  "Partly, and we are the ones who measured it. EXP-04 fits a method on the "
  "rule's own cut-offs and scores exactly 100% — that is the cheating "
  "ceiling. Our own system learns different cut-offs so it cannot do that. The "
  "human validation study is built but not yet run, and that is our biggest "
  "open weakness."),
 ("5. Why is 44.3% an important number?",
  "Because 44.3% of all store-product-days contain some stockout. Selling out "
  "is normal in fresh grocery. If we had called all of it a disruption we would "
  "have declared half the dataset broken. Defining it relative to each item's "
  "own history brings it down to 7.82%."),
 ("6. What exactly does the AI do, and what is it not allowed to do?",
  "Three things only: rank the candidate chains the map retrieved, explain the "
  "chosen one quoting evidence codes, or refuse. It is never allowed to "
  "discover a cause. That comes from the map. We designed it this way because "
  "there is credible criticism that AI imitates causal language without "
  "reasoning, and we assumed that criticism is correct."),
 ("7. How do you know the AI is not making things up?",
  "Every sentence must quote the identity code of a specific evidence link "
  "from a table in the prompt, and a twelve-line function checks every quote "
  "against the real map. Across 300 runs: zero bad citations, zero invented "
  "step names."),
 ("8. What is your single strongest claim?",
  "That multi-step search is necessary. Cutting to one step costs 40.33 points, "
  "and the reason is structural: 65% of failed-delivery cases find no chain at "
  "all, because supply causes only reach the symptom through an in-between "
  "step. That argument follows from the shape of the map, so it does not depend "
  "on the AI, the prompt, or even our labels."),
 ("9. What does EXP-06 beating EXP-05 by 14 points actually prove?",
  "That the AI's judgement is doing real work. The two use byte-identical "
  "search — same map, same candidates, same order. On the 40 cases where "
  "the top two chains are nearly tied, we are right 82.5% of the time and "
  "mechanical choosing is right 0%, because average strengths cannot judge an "
  "individual case."),
 ("10. Why did rain cause so much trouble?",
  "It is the clearest mechanism in the thesis. We showed the AI the rainfall in "
  "millimetres but never what is normal for that city, so it could not tell "
  "whether 6mm was unusual. Recall was 0.091. Giving it similar past cases "
  "raised it to 0.682 — it swapped a missing statistic for an example. The "
  "map alone got 0.182; our full system got 0.742."),
 ("11. Why is directional accuracy not enough on its own?",
  "Because it can be cheated by predicting short chains. A two-step chain has "
  "only one pair to order, so ordering is almost free. EXP-03 scored 0.875 on "
  "ordering while finding 5% of the middle steps. Hop completeness is what "
  "exposes that, so the two must always be reported together."),
 ("12. Why run everything three times?",
  "Because the AI is not repeatable even with randomness set to zero and a "
  "fixed seed. Three runs agreed on only 62–83% of cases. That sets a "
  "noise floor of about 4 points, and we refuse to claim any smaller "
  "difference. Two of our runs scored identically while disagreeing on 19 "
  "cases."),
 ("13. Why did you lock away 100 test cases?",
  "To catch ourselves tuning. All development used the first 100. We opened the "
  "other 100 once, changed nothing, and our naming advantage over cheap "
  "similarity retrieval went to exactly zero — so we withdrew that claim. "
  "Our chain advantage roughly doubled, which is how we know that one is real."),
 ("14. Two of your own components do nothing. Why keep them in the thesis?",
  "Because a null result is information somebody building this needs. It is "
  "also explainable: with only 13 links and an allowed-links filter, there are "
  "hardly any competing chains for strengths to choose between, and where there "
  "are, the AI chooses. The strengths still justify which links exist, which is "
  "what makes the map defensible rather than hand-drawn."),
 ("15. Your system scores better with refusal switched off. Isn't that "
  "embarrassing?",
  "It is a measurement, and most papers never make it. All 7 refusals were "
  "cases where the search found no chain, and all 7 were the same cause. "
  "Falling back to plain AI answers 4 of 7 correctly. So the honest "
  "recommendation is a hybrid that scores 82.67% — better than the system "
  "we originally proposed."),
 ("16. Why include 20,000 normal days when building the map?",
  "Because if the data contains only failures, every case has already failed, "
  "the probability of failure is 100%, and every relationship measured into "
  "failure collapses to meaning nothing. The normal days provide the "
  "denominator."),
 ("17. There is one link you could not measure. What did you do?",
  "It spans a day boundary — today's hidden demand affects tomorrow's "
  "order — so it cannot be measured inside one day's record. We kept it at "
  "a neutral value and labelled it \"structural: not estimable within-case\". "
  "Deleting it would have destroyed the feedback loop; inventing a number would "
  "have been dishonest."),
 ("18. What was the most useful bug you found?",
  "The seed never reached the AI, so our headline 85% was one uncontrolled roll "
  "of the dice. Re-running properly gave 79%. The lesson is to check your best "
  "result hardest, because it is the one you are least motivated to doubt. A "
  "close second: an experiment that ran successfully while testing nothing at "
  "all."),
 ("19. Can this be used in a real company?",
  "As triage, yes. At confidence 0.90 or above it answers about 40% of cases at "
  "92–98% accuracy and sends the rest to a person. And the depth split "
  "gives a practical rule: on held-out data we win long chains by 16 points and "
  "lose short ones, so route by chain depth and use both methods."),
 ("20. If you started again, what would you change?",
  "Three things. Run the human annotation study first, because it conditions "
  "how every naming result should be read. Build the hybrid from the start, "
  "since the evidence prefers it to our proposal. And set search depth to three "
  "rather than five, because five buys nothing."),
]
for q, a in QA:
    qa(q, a)

F.append(Spacer(1, 14))
note("<b>Final note.</b> If you remember only one thing, remember the order of "
     "the work rather than the AI. Decide what you are measuring and make it "
     "relative to the thing itself. Build an answer key you can defend, and "
     "freeze it. Check the problem is solvable before trying to solve it. Give "
     "the AI a narrow job and verify every claim it makes. Then take your own "
     "system apart and report which pieces turn out to be useless. The AI was "
     "the easy part, and the last part.")

# ===========================================================================
doc = BaseDocTemplate(str(OUT), pagesize=A4, leftMargin=LM, rightMargin=RM,
                      topMargin=TM, bottomMargin=BM,
                      title="Student Understanding Guide",
                      author="Candidate",
                      subject="Thesis coding and experiments, explained simply")
frame = Frame(LM, BM, CW, H - TM - BM, id="body", leftPadding=0,
              rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate(id="std", frames=[frame])])
doc.build(F)

print(f"written: {OUT}")
print(f"size   : {OUT.stat().st_size/1024:.0f} KB")
