"""Generate the supervisor methodology plan as a plain black-and-white PDF.

Run:  python -m src.reporting.make_supervisor_pdf
Out:  docs/Thesis_Coding_and_Experimental_Methodology_Plan.pdf
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, KeepTogether, PageBreak,
                                PageTemplate, Paragraph, Preformatted, Spacer,
                                Table, TableStyle)

OUT = Path(__file__).resolve().parents[2] / "docs" / \
    "Thesis_Coding_and_Experimental_Methodology_Plan.pdf"

BLACK = colors.black
GREY = colors.Color(0.45, 0.45, 0.45)
RULE = colors.Color(0.70, 0.70, 0.70)
FAINT = colors.Color(0.88, 0.88, 0.88)

W, H = A4
LM = RM = 2.2 * cm
TM = 2.2 * cm
BM = 2.0 * cm
CONTENT_W = W - LM - RM

ss = getSampleStyleSheet()


def S(name, **kw):
    base = dict(name=name, fontName="Times-Roman", fontSize=9.5, leading=13.5,
                textColor=BLACK, spaceBefore=0, spaceAfter=0)
    base.update(kw)
    return ParagraphStyle(**base)


BODY = S("body", alignment=TA_JUSTIFY, spaceAfter=6)
BODY_T = S("bodyt", alignment=TA_JUSTIFY, spaceAfter=3)
SMALL = S("small", fontSize=8.5, leading=11.5, spaceAfter=4)
NOTE = S("note", fontSize=8.5, leading=11.5, textColor=GREY, spaceAfter=6)
H1 = S("h1", fontName="Helvetica-Bold", fontSize=15, leading=19,
       spaceBefore=6, spaceAfter=9)
H2 = S("h2", fontName="Helvetica-Bold", fontSize=11.5, leading=15,
       spaceBefore=13, spaceAfter=6)
H3 = S("h3", fontName="Helvetica-BoldOblique", fontSize=10, leading=13,
       spaceBefore=10, spaceAfter=4)
PART = S("part", fontName="Helvetica-Bold", fontSize=13, leading=17,
         spaceBefore=4, spaceAfter=4, textColor=BLACK)
CELL = S("cell", fontSize=8.3, leading=10.6)
CELLB = S("cellb", fontName="Times-Bold", fontSize=8.3, leading=10.6)
CELLH = S("cellh", fontName="Helvetica-Bold", fontSize=8, leading=10.4)
MONO = S("mono", fontName="Courier", fontSize=7.6, leading=9.8)
TITLE = S("title", fontName="Helvetica-Bold", fontSize=19, leading=24,
          alignment=TA_CENTER, spaceAfter=8)
SUBT = S("subt", fontName="Helvetica", fontSize=12, leading=16,
         alignment=TA_CENTER, spaceAfter=6)
CTR = S("ctr", alignment=TA_CENTER, spaceAfter=3)

F = []


def p(txt, style=BODY):
    F.append(Paragraph(txt, style))


def h1(txt):
    F.append(Paragraph(txt, H1))
    F.append(_hr(1.0))
    F.append(Spacer(1, 5))


def h2(txt):
    F.append(Paragraph(txt, H2))


def h3(txt):
    F.append(Paragraph(txt, H3))


def sp(x=6):
    F.append(Spacer(1, x))


def _hr(w=0.6, col=BLACK):
    t = Table([[""]], colWidths=[CONTENT_W], rowHeights=[0.5])
    t.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), w, col)]))
    return t


def hr(w=0.6):
    F.append(_hr(w))


def table(rows, widths, header=True, align_right=(), small=False,
          span_all_first=False):
    st = CELL if not small else S("c2", fontSize=7.6, leading=9.8)
    data = []
    for i, row in enumerate(rows):
        out = []
        for j, c in enumerate(row):
            if i == 0 and header:
                out.append(Paragraph(str(c), CELLH))
            else:
                style = st
                if str(c).startswith("**") and str(c).endswith("**"):
                    c = str(c)[2:-2]
                    style = CELLB
                out.append(Paragraph(str(c), style))
        data.append(out)

    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    cmds = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 0), (-1, -1), 0.3, FAINT),
    ]
    if header:
        cmds += [("LINEABOVE", (0, 0), (-1, 0), 0.9, BLACK),
                 ("LINEBELOW", (0, 0), (-1, 0), 0.7, BLACK)]
    cmds.append(("LINEBELOW", (0, -1), (-1, -1), 0.9, BLACK))
    for c in align_right:
        cmds.append(("ALIGN", (c, 1), (c, -1), "RIGHT"))
    t.setStyle(TableStyle(cmds))
    F.append(t)
    sp(8)


def pre(txt):
    F.append(Preformatted(txt, MONO))
    sp(6)


def bullets(items, style=BODY):
    for it in items:
        F.append(Paragraph(f"•&nbsp;&nbsp;{it}", style))
    sp(4)


# ============================================================ TITLE PAGE
F.append(Spacer(1, 3.4 * cm))
p("Thesis Coding and Experimental Methodology Plan", TITLE)
sp(4)
F.append(_hr(1.2))
sp(14)
p("GenAI-Based Multi-Hop Root Cause Analysis<br/>for Supply Chain Disruptions", SUBT)
p("<i>Deriving Ground Truth and Evidence-Grounded Explanations<br/>"
  "for Retail Stockout Diagnosis</i>",
  S("s2", fontSize=10.5, leading=14, alignment=TA_CENTER, spaceAfter=4))
sp(18)
F.append(_hr(0.6, RULE))
sp(16)

meta = [
    ["Document type", "Methodology and implementation plan for supervisory review"],
    ["Prepared", "25 September 2026"],
    ["Submission deadline", "2 December 2026"],
    ["Status", "Design complete; pre-registration frozen; implementation begun"],
    ["Primary dataset", "FreshRetailNet-50K (4,500,000 records)"],
    ["Evaluation set", "200 cases, built and frozen"],
    ["Verification hash", "bfeb38a57954b3db"],
]
t = Table([[Paragraph(f"<b>{a}</b>", CELL), Paragraph(b, CELL)] for a, b in meta],
          colWidths=[5.0 * cm, CONTENT_W - 5.0 * cm])
t.setStyle(TableStyle([
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ("LINEBELOW", (0, 0), (-1, -1), 0.3, FAINT),
]))
F.append(t)
sp(22)
p("Prepared by the candidate for review by the project supervisor. "
  "Section 15 lists the decisions on which supervisory input is requested.",
  S("tp", fontSize=9, leading=12.5, alignment=TA_CENTER, textColor=GREY))
F.append(PageBreak())

# ============================================================ PURPOSE
h1("Purpose of This Document")

p("This document sets out the implementation methodology for the thesis, from raw "
  "data through to final evaluation. It has been prepared following a period of "
  "detailed data profiling, during which several assumptions in the approved "
  "proposal were tested directly against the data. Some did not hold. This document "
  "records what was found, what changed as a result, and what is now proposed.")

h3("What the coding methodology will implement")
p("A diagnostic system that accepts an observed retail stockout and returns the "
  "chain of events that caused it, expressed in business language, with every claim "
  "traceable to a specific piece of evidence. Supporting this is a labelled benchmark "
  "derived from operational data rather than manual annotation, which is the study's "
  "principal methodological contribution.")

h3("What has already been completed")
bullets([
    "Full profiling of all three candidate datasets, with measured statistics",
    "Dataset selection against ten predefined criteria",
    "Ground-truth derivation method, validated on all 4,500,000 records",
    "A 200-case evaluation set, built, verified and frozen",
    "Repository structure, configuration system and 33 passing tests",
    "Pre-registration of twelve design decisions before any model was run",
])

h3("What remains to be implemented")
bullets([
    "Causal graph construction and the retrieval engine",
    "The generative reasoning layer and its grounding checks",
    "Annotation of the 200-case evaluation set",
    "Execution of the experimental programme and statistical analysis",
])

h3("What is requested of the supervisor")
p("Section 15 sets out five decisions grouped by whether they require approval, "
  "confirmation, or a stated preference. One of these asks for approximately "
  "twenty-six hours of the supervisor's time as second annotator between weeks "
  "three and six, and is flagged here because it is the most substantial request "
  "in the document.")

sp(8)
hr(0.6)
sp(6)
p("<b>A note on status markers.</b> Throughout this document, claims are marked to "
  "distinguish what has been established from what is anticipated. "
  "<b>[MEASURED]</b> denotes a figure computed from the data. "
  "<b>[IMPLEMENTED]</b> denotes code that exists and is tested. "
  "<b>[PLANNED]</b> denotes work not yet begun. "
  "<b>[EXPECTED]</b> denotes an anticipated outcome that has not been observed. "
  "No experimental result is reported in this document, because no experiment "
  "has yet been run.", NOTE)

F.append(PageBreak())

# ============================================================ PART A
p("Part A", PART)
h1("1. Executive Summary")

h3("Research problem")
p("Supply chain monitoring systems report symptoms rather than causes. A planner is "
  "told that a store has run out of stock, but not whether the delivery failed, "
  "arrived late, was overwhelmed by demand, or was too small to begin with. Each "
  "requires a different response. The actionable cause is often several steps "
  "removed from the visible symptom, and each intermediate step looks unremarkable "
  "in isolation.")

h3("Proposed solution")
p("A framework that traces the chain backwards from symptom to root cause over a "
  "causal knowledge graph, and uses a language model to rank candidate chains, "
  "explain the chosen one in business language, and decline when evidence is "
  "insufficient. Causal structure is established by temporal ordering and statistical "
  "testing; the language model is deliberately not asked to infer causation.")

h3("Data")
table([
    ["Dataset", "Records", "Role", "Basis"],
    ["FreshRetailNet-50K", "4,500,000", "**Primary**",
     "Scored 29 of 30 against the selection criteria"],
    ["Supplier network", "17,474 edges", "Tertiary",
     "Real multi-tier topology; ground truth computable without annotation"],
    ["LaDe last-mile delivery", "472,419", "Contingent",
     "Scored 9 of 30; fails the multi-hop requirement structurally"],
], [4.0 * cm, 2.2 * cm, 2.1 * cm, CONTENT_W - 8.3 * cm])

h3("Technical approach")
p("Data profiling; entity-relative feature construction; ground-truth derivation from "
  "failure timing; causal graph construction under temporal, ontological and "
  "statistical constraints; multi-hop retrieval; constrained generative reasoning with "
  "automatic fabrication detection; comparison against five reference conditions; "
  "paired statistical testing.")

h3("Current progress")
table([
    ["Completed [IMPLEMENTED]", "In progress", "Planned [PLANNED]"],
    ["Dataset profiling (all three)<br/>"
     "Data-quality analysis<br/>"
     "Ground-truth derivation<br/>"
     "200-case evaluation set (frozen)<br/>"
     "Repository and configuration<br/>"
     "33 automated tests<br/>"
     "Pre-registration D-001 to D-012",
     "Ingest and baseline modules<br/>"
     "Annotation instrument<br/>"
     "Causal graph construction",
     "Retrieval engine<br/>"
     "Generative reasoning layer<br/>"
     "Annotation of 200 cases<br/>"
     "Experimental programme<br/>"
     "Statistical analysis<br/>"
     "Explainability analysis"],
], [CONTENT_W / 3] * 3)

h3("Supervisor decisions required")
bullets([
    "Approval of the scope refinement described in Section 2",
    "Approval of the dataset selection in Section 3",
    "Confirmation of the ethics position for annotation (Section 15)",
    "<b>Confirmation of availability as second annotator, approximately 26 hours "
    "across weeks 3 to 6</b>",
    "Preference on experimental tier, which determines cost and coverage",
])

F.append(PageBreak())

# ============================================================ SECTION 2
h1("2. Changes From the Approved Proposal")

p("The approved proposal was written before the datasets had been examined in "
  "detail. Profiling tested its assumptions directly. The changes below are presented "
  "as scope refinement following preliminary data profiling and methodological "
  "assessment. Each is stated with the evidence that prompted it.")

table([
    ["Original proposal", "Current methodology", "Reason", "Evidence", "Impact"],
    ["Three datasets combined into one causal chain",
     "One primary dataset; two retained in reduced roles",
     "The three share no entity key, no overlapping period and no common industry sector",
     "Cross-dataset joinability analysis",
     "Focused analysis; cross-dataset causal claims withdrawn"],
    ["Agentic AI / multi-agent component",
     "Removed from the core experiment",
     "No research question and no measurable evaluation criterion could be defined",
     "Scope analysis against RQs",
     "Moved to future work"],
    ["Corrective action generation",
     "Removed from the core experiment",
     "Requires a validation instrument that cannot be built in the timeframe",
     "Methodological scope assessment",
     "Moved to future work"],
    ["SHAP and LIME for explainability",
     "Counterfactual path ablation",
     "SHAP and LIME explain feature attributions of a predictive model; the "
     "architecture uses graph retrieval and constrained generation",
     "Architecture review",
     "Explainability method now matches the system"],
    ["Single aggregate evaluation",
     "Two separate tasks (localisation, chain reconstruction)",
     "51.53% of cases have chains of two hops or fewer; a single figure would "
     "overstate multi-hop performance",
     "Chain-depth measurement",
     "Multi-hop claim confined to where it applies"],
    ["Gap stated as no prior work traces multi-hop disruptions",
     "Narrower claim: prior work is confined to single organisations or verticals, "
     "offers no shared benchmark, and does not report explanation faithfulness",
     "The original claim is contradicted by two entries in the proposal's own "
     "comparison table",
     "Literature review re-reading",
     "Gap statement now defensible"],
], [3.0 * cm, 3.2 * cm, 3.6 * cm, 2.6 * cm, CONTENT_W - 12.4 * cm], small=True)

h3("2.1 On the reduction to one primary dataset")
p("The proposal implied that a stockout in the retail data could be traced upstream "
  "to a shipment in the delivery data and further to a supplier in the network data. "
  "Profiling established that no such path exists. The datasets originate from "
  "different organisations, cover different periods, and share no common identifier. "
  "The supplier network moreover contains only heavy industry, steel, automotive, "
  "chemicals, energy and mining, with no food or grocery sector present, so even a "
  "semantic bridge to fresh-produce retail is indefensible.")
p("The response is not to abandon the research question but to answer it within a "
  "dataset where it is genuinely answerable. The proposal's own motivating example "
  "names four possible causes of a stockout: high demand, a supplier delay, low "
  "warehouse inventory, and an earlier planning decision. All four are directly "
  "observable in the primary dataset.")

h3("2.2 On the removal of the agentic and corrective-action components")
p("Both appeared in the proposal without an associated research question or "
  "evaluation metric. An unevaluated component cannot support a claim, and in the "
  "available time no credible evaluation instrument could be constructed for either. "
  "They are named explicitly in future work rather than quietly dropped.")

h3("2.3 A correction found during implementation")
p("During verification, an automated cross-check compared derived features against "
  "the source data and found a one-hour error in the trading window definition. The "
  "window had been implemented as hours 6 to 22; the dataset's own stockout counter "
  "covers hours 6 to 21. Hour 22 carries a mean of 0.004 units sold at a 96% "
  "stockout rate and is evidently post-closing.")
p("The error produced spurious detections of mid-day restocking, which in turn "
  "mislabelled some failed deliveries as late ones. It was corrected, an assertion "
  "was added that aborts the build if the window ever again disagrees with the source "
  "column, and the affected figures were revised throughout. This is recorded as "
  "decision D-012 and is reported here because it was found by the verification "
  "protocol working as intended, before annotation began.")

F.append(PageBreak())

# ============================================================ SECTION 3
h1("3. Dataset Selection")

h3("3.1 Candidate datasets")
p("All three datasets named in the proposal were profiled in full. [MEASURED]")

table([
    ["Property", "FreshRetailNet-50K", "LaDe", "Supplier network"],
    ["Source", "Dingdong Inc. (Hugging Face)", "Cainiao Network (SJTU-TES)",
     "sara-almahri repository"],
    ["Records", "4,500,000", "472,419", "17,474 edges"],
    ["Variables", "19", "15", "9"],
    ["Entities", "18 cities, 898 stores, 865 products",
     "3 cities, 134 stations, 1,870 couriers", "6,495 firms, 23 industries"],
    ["Time period", "90 days (28 Mar - 25 Jun 2024)", "15 days (18 Mar - 1 Apr)",
     "None"],
    ["Target variable", "Hourly stock availability, recorded",
     "None; lateness must be defined by threshold", "None; no events"],
    ["Observations per record", "24 hourly values", "2 timestamps", "0"],
    ["Missing values", "None in date or sales fields",
     "Two coordinate columns 100% null; no year in timestamps",
     "Two relationship columns constant"],
    ["Duplicates", "None", "None", "None"],
    ["Licensing", "CC-BY-4.0", "To verify", "To verify"],
], [2.6 * cm, 4.4 * cm, 4.6 * cm, CONTENT_W - 11.6 * cm], small=True)

h3("3.2 Dataset-selection criteria")
p("Ten criteria were defined before scoring, derived from the requirements of a "
  "multi-hop causal study rather than from predictive performance.")

table([
    ["#", "Criterion", "Why it is necessary"],
    ["C1", "Observed symptom",
     "If the outcome must be inferred by an arbitrary threshold, every result "
     "inherits that choice"],
    ["C2", "Derivable ground truth",
     "Root causes must be establishable without exhaustive manual annotation, or the "
     "study cannot be completed"],
    ["C3", "Temporal resolution",
     "Causal precedence requires showing that the cause occurred before the effect"],
    ["C4", "Temporal extent",
     "Baselines and lagged testing require repeated observations per entity"],
    ["C5", "Causes co-located",
     "Plausible causes must exist in the same records, not require external joins"],
    ["C6", "Multi-hop depth",
     "Chains of three or more observed hops must exist, not be constructed by the researcher"],
    ["C7", "Entity hierarchy",
     "Conditional baselines require repeated observations of the same entity"],
    ["C8", "Statistical power",
     "Sufficient cases per root-cause class for significance testing"],
    ["C9", "Internal generalisation",
     "Ability to hold out unseen entities or time periods"],
    ["C10", "Data integrity", "Complete, usable fields without fatal nulls"],
], [1.0 * cm, 3.4 * cm, CONTENT_W - 4.4 * cm], small=True)

h3("3.3 Scoring methodology")
p("Each dataset was scored 0 to 3 against each criterion, where 0 indicates the "
  "criterion is not met at all, 1 indicates it is met poorly, 2 adequately, and 3 "
  "strongly. The purpose was not to select a dataset on modelling performance, which "
  "cannot be known in advance, but to identify the dataset providing the strongest "
  "methodological foundation for answering the research questions. Criteria C1, C2, "
  "C3 and C6 were designated non-negotiable: a dataset scoring 0 on any of these "
  "cannot support a multi-hop causal study regardless of its other merits.")

table([
    ["Criterion", "FreshRetailNet", "LaDe", "Supplier"],
    ["C1 Observed symptom (non-negotiable)", "3", "0", "0"],
    ["C2 Derivable ground truth (non-negotiable)", "3", "0", "1"],
    ["C3 Temporal resolution (non-negotiable)", "3", "2", "0"],
    ["C4 Temporal extent", "2", "0", "0"],
    ["C5 Causes co-located", "3", "1", "0"],
    ["C6 Multi-hop depth (non-negotiable)", "3", "0", "3"],
    ["C7 Entity hierarchy", "3", "3", "2"],
    ["C8 Statistical power", "3", "3", "2"],
    ["C9 Internal generalisation", "3", "0", "1"],
    ["C10 Data integrity", "3", "0", "1"],
    ["**Total (max 30)**", "**29**", "**9**", "**10**"],
    ["**Non-negotiable failures**", "**0**", "**2**", "**3**"],
], [8.2 * cm, 2.8 * cm, 2.6 * cm, CONTENT_W - 13.6 * cm], align_right=(1, 2, 3))

h3("3.4 Final dataset decision")
p("<b>Selected: FreshRetailNet-50K, scoring 29 of 30 with no non-negotiable "
  "failures.</b> It is the only candidate in which root-cause labels can be derived "
  "from the data rather than hand-assigned, which is what makes a benchmark of "
  "meaningful scale achievable within the project timeframe.")

p("<b>Acknowledged limitations.</b> Ninety days does not support seasonal analysis; "
  "claims are restricted to day-of-week effects. Findings derive from a single "
  "retailer in a single country and are not claimed to generalise to other sectors.")

p("<b>Disposition of the other two datasets.</b> The supplier network is retained for "
  "propagation experiments, because its multi-tier topology is real and ground truth "
  "is computed from graph reachability rather than annotated, costing approximately "
  "three days with no annotation burden. The delivery dataset is retained as a "
  "contingent secondary demonstration if the schedule permits; it fails the multi-hop "
  "criterion structurally, because each order carries only two timestamps and "
  "therefore only one measurable interval, so any intermediate chain steps would be "
  "constructions of the researcher rather than observations.")

F.append(PageBreak())

# ============================================================ PART B
p("Part B", PART)
h1("4. Dataset Profiling Results")

p("All figures in this section were computed directly from the source files. "
  "[MEASURED]")

h3("4.1 Structural profiling")
table([
    ["Property", "Value"],
    ["Rows", "4,500,000"],
    ["Columns", "19"],
    ["Grain", "store x product x day"],
    ["Underlying hourly observations", "approximately 108,000,000"],
    ["Date range", "2024-03-28 to 2024-06-25 (90 days)"],
    ["Cities / stores / products", "18 / 898 / 865"],
    ["Category hierarchy", "3 levels"],
    ["Array columns", "hours_sale (float), hours_stock_status (integer), 24 values each"],
    ["Trading window", "hours 6 to 21 inclusive, verified against the source counter"],
], [6.0 * cm, CONTENT_W - 6.0 * cm])

h3("4.2 Data-quality profiling")
table([
    ["Check", "Result"],
    ["Missing values in date and sales fields", "None"],
    ["Array length consistency", "All 24 elements"],
    ["Duplicate store-product-day keys", "None"],
    ["Impossible values (negative sales, onset outside window)", "None"],
    ["Precision required for hourly sales", "Two decimal places"],
    ["Derived features versus source counter", "Exact agreement after D-012 correction"],
], [10.0 * cm, CONTENT_W - 10.0 * cm])

h3("4.3 Distribution analysis")
p("<b>Stockout prevalence.</b> 1,992,006 records, or 44.3%, contain at least one "
  "stockout hour. In fresh grocery, selling out is routine operation rather than "
  "disruption. Applying a series-relative definition, exceeding that store-product's "
  "own 90th percentile with a minimum of three hours, reduces this to 351,739 "
  "records, or 7.82%.")

p("<b>Stockout onset hour.</b> The distribution is bimodal, which is the central "
  "finding of the profiling work and is discussed in Section 5.")

table([
    ["Onset hour", "Share", "Reading"],
    ["06 (store opening)", "7.8%", "Opened already empty"],
    ["07 to 09", "7.0%", "Early depletion"],
    ["10 to 15", "38.7%", "Progressive midday depletion"],
    ["16 to 18", "28.5%", "Evening demand peak"],
    ["19 to 21", "18.0%", "Late depletion"],
], [4.4 * cm, 2.6 * cm, CONTENT_W - 7.0 * cm], align_right=(1,))

p("<b>Covariate distributions across outcome groups.</b> This result determined the "
  "entire feature design and is discussed as Finding 3 in Section 6.")

table([
    ["Measured mean", "Supply-side failure", "Demand-driven", "Unaffected day"],
    ["discount", "0.911", "0.911", "0.916"],
    ["activity_flag", "0.422", "0.426", "0.391"],
    ["precipitation", "3.06", "3.22", "3.20"],
], [4.2 * cm, 4.0 * cm, 3.4 * cm, CONTENT_W - 11.6 * cm], align_right=(1, 2, 3))

h3("4.4 Profiling conclusion")
p("Profiling changed the research design in four respects. First, it established "
  "that a stockout cannot serve as the symptom without a series-relative definition, "
  "since almost half of all records contain one. Second, it revealed the onset-hour "
  "bimodality on which the ground-truth method rests. Third, it showed that raw "
  "covariates cannot discriminate between causes, requiring all features to be "
  "expressed as deviation from each entity's own history. Fourth, it demonstrated "
  "that the three datasets cannot be joined, prompting the scope refinement in "
  "Section 2.")

F.append(PageBreak())

# ============================================================ SECTION 5
h1("5. Ground-Truth Discovery")

h3("Initial assumption")
p("The proposal assumed, as most work in this area does, that establishing the root "
  "cause of a disruption would require expert annotation. On that assumption the "
  "achievable corpus would have been a few hundred hand-labelled cases, which is "
  "what comparable studies report.")

h3("What the data showed")
p("The hour at which a stockout begins carries causal information. A store that "
  "opens at 06:00 already out of stock did not sell out, because no trading had "
  "occurred; the replenishment failed. A store that has stock at opening and empties "
  "during the afternoon after selling faster than its own norm was overwhelmed by "
  "demand. The same symptom, two structurally different causes, distinguished by "
  "timing alone.")

p("The measured onset distribution is bimodal, with a spike at the opening hour and "
  "a second concentration during the evening peak. These are not one phenomenon with "
  "a spread; they are two phenomena. [MEASURED]")

h3("A refinement found during validation")
p("The initial rule treated every stockout present at opening as a failed delivery. "
  "Testing this across all 4,500,000 records showed that of 280,921 such cases, "
  "35.29% are restocked later the same day. That is a late delivery, not a missing "
  "one, and a planner would respond differently to each. The class was therefore "
  "split in two. [MEASURED]")

table([
    ["Opening stockouts", "Count", "Share", "Interpretation"],
    ["Stays empty all day", "181,784", "64.71%", "Delivery never arrived"],
    ["Restocked later that day", "99,137", "35.29%", "Delivery arrived late"],
    ["**Total**", "**280,921**", "**100%**", ""],
], [4.4 * cm, 2.4 * cm, 2.0 * cm, CONTENT_W - 8.8 * cm], align_right=(1, 2))

h3("Operational definition of the ground truth")
p("The derived label is not claimed to be ground truth merely because it can be "
  "computed. It is an operational definition, stated explicitly, applied "
  "deterministically, and validated against independent human judgement on a "
  "stratified sample. Agreement between the derived labels and the human annotations "
  "is itself a reported result, and it caps the performance any system can achieve "
  "against these labels. The derivation rule is never adjusted to improve that "
  "agreement, because doing so would contaminate the evaluation.")

table([
    ["Class", "Rule", "Cases", "Share"],
    ["REPLENISHMENT_FAILURE", "Opens empty, stock never returns", "82,683", "23.51%"],
    ["CHRONIC_UNDERSTOCK", "No rate surge, frequent prior stockouts", "71,308", "20.27%"],
    ["DEMAND_SURGE_PROMO", "Rate surge with promotion active", "69,613", "19.79%"],
    ["DEMAND_SURGE_UNEXPLAINED", "Rate surge, no identified driver", "46,324", "13.17%"],
    ["AMBIGUOUS", "Matches no rule; retained for abstention testing", "41,400", "11.77%"],
    ["DEMAND_SURGE_WEATHER", "Rate surge with rainfall anomaly", "23,183", "6.59%"],
    ["LATE_REPLENISHMENT", "Opens empty, stock returns later", "17,228", "4.90%"],
    ["**Attributable total**", "", "**310,339**", "**88.23%**"],
], [4.6 * cm, 6.0 * cm, 2.2 * cm, CONTENT_W - 12.8 * cm], align_right=(2, 3))

h3("Reproducibility of the derivation")
pre("""raw parquet (4,500,000 rows)
   |
   v  explode 24-hour arrays
onset hour, duration, pre-onset sales rate, restock flag
   |
   v  entity-relative standardisation (store x product x weekday)
deviation scores; absolute values discarded
   |
   v  series-relative symptom filter (own p90, minimum 3 hours)
351,739 disruption-grade cases (7.82%)
   |
   v  deterministic attribution, thresholds frozen in advance
310,339 attributable + 41,400 ambiguous
   |
   v  stratified sampling, seed 42
200-case evaluation set, hash bfeb38a57954b3db
   |
   v  blind human annotation (Weeks 3 to 6)
validated ground truth + agreement statistic""")

p("Thresholds were selected by sensitivity analysis across twelve configurations "
  "against criteria declared beforehand, then frozen. The full record is in "
  "Section 14.")

F.append(PageBreak())

# ============================================================ SECTION 6
h1("6. Findings Already Established")

p("These results exist independently of any model and are reported as measured. "
  "No experimental comparison has yet been run. [MEASURED]")

h3("Finding 1 - Stockout onset time is bimodal")
table([
    ["Aspect", "Detail"],
    ["Analysis performed", "Distribution of first stockout hour within the trading window"],
    ["Method", "Frequency analysis across 181,435 stockout events in a 400,000-record sample"],
    ["Result", "Two distinct modes: 7.8% at the opening hour, 28.5% concentrated at 16:00 to 18:00"],
    ["Interpretation", "The two modes correspond to supply-side and demand-side failure respectively"],
    ["Limitation", "Bimodality is a statistical pattern; the causal reading is an operational "
     "definition requiring human validation, which is scheduled"],
], [3.6 * cm, CONTENT_W - 3.6 * cm])

h3("Finding 2 - Opening stockouts separate into two failure modes")
table([
    ["Aspect", "Detail"],
    ["Analysis performed", "Detection of 1 to 0 transitions in hourly stock status within trading hours"],
    ["Method", "Vectorised transition detection across all 4,500,000 records"],
    ["Result", "Of 280,921 opening stockouts, 64.71% remain empty and 35.29% are restocked"],
    ["Interpretation", "Failed and late deliveries are operationally distinct and separable"],
    ["Limitation", "Restocking is inferred from stock status, not from delivery records, which are "
     "not present in the dataset"],
], [3.6 * cm, CONTENT_W - 3.6 * cm])

h3("Finding 3 - Raw covariates do not discriminate between causes")
p("This finding requires careful statement, because it is easily over-read.")

table([
    ["Aspect", "Detail"],
    ["Covariates tested", "discount level, promotion activity flag, precipitation"],
    ["Method", "Group means compared across three outcome groups: supply-side failures, "
     "demand-driven stockouts, and unaffected days"],
    ["Result", "discount 0.911 / 0.911 / 0.916; activity 0.422 / 0.426 / 0.391; "
     "precipitation 3.06 / 3.22 / 3.20"],
    ["Interpretation", "In absolute terms these covariates carry negligible discriminative "
     "signal between the groups"],
    ["What it does NOT prove", "It does not prove these variables are causally irrelevant. It "
     "shows that absolute values do not separate the groups. The same variables expressed as "
     "deviation from an entity's own history may well discriminate, and testing that is part of "
     "the planned work"],
    ["Consequence", "All features are computed as entity-relative deviations. Whether this "
     "achieves separation is a validation gate scheduled for Week 1 and has not yet been run"],
], [3.6 * cm, CONTENT_W - 3.6 * cm])

h3("Finding 4 - A multi-day feedback pattern is present and common")
table([
    ["Aspect", "Detail"],
    ["Analysis performed", "Detection of consecutive-day sequences in which a suppressed-demand "
     "day precedes an opening stockout"],
    ["Method", "Lagged comparison on the full daily series per store-product"],
    ["Result", "11,303 cases across 9,176 series, 875 stores and all 18 cities, mean duration "
     "15.29 hours, mean prior-day demand deviation 2.56 standard deviations"],
    ["Interpretation", "Consistent with the censored-demand mechanism the dataset was published "
     "to study: a stockout suppresses recorded demand, depressing subsequent replenishment"],
    ["Limitation", "The pattern is observational. Causal attribution is what the framework is "
     "designed to test, and has not yet been tested"],
], [3.6 * cm, CONTENT_W - 3.6 * cm])

h3("Finding 5 - Causal chain depth varies substantially")
table([
    ["Hops", "Cases", "Share", "Band"],
    ["1", "71,308", "22.98%", "Shallow"],
    ["2", "88,608", "28.55%", "Shallow"],
    ["3", "46,324", "14.93%", "Medium"],
    ["4", "92,796", "29.90%", "Deep"],
    ["6", "11,303", "3.64%", "Deep"],
    ["**Mean 2.66, maximum 6**", "**310,339**", "**100%**", ""],
], [3.0 * cm, 3.0 * cm, 2.6 * cm, CONTENT_W - 8.6 * cm], align_right=(1, 2))
p("51.53% of cases have chains of two hops or fewer. This is why evaluation is split "
  "into two tasks rather than reported as a single figure, as described in Section 9.")

h3("Finding 6 - Disruption is separable from routine depletion")
p("44.3% of records contain a stockout; 7.82% qualify as disruption-grade under a "
  "series-relative definition. Without this distinction, nearly half the dataset would "
  "be labelled as disrupted and the evaluation would be meaningless.")

F.append(PageBreak())

# ============================================================ PART C
p("Part C", PART)
h1("7. Research Questions, Aim and Objectives")

h3("Aim")
p("To develop and empirically evaluate a generative-AI framework that reconstructs "
  "multi-step causal chains underlying retail supply chain disruptions, produces "
  "explanations grounded in verifiable evidence, and withholds judgement where "
  "evidence is insufficient, supported by a reproducible benchmark derived from "
  "operational data rather than manual annotation.")

h3("Research questions")
table([
    ["ID", "Question"],
    ["RQ1", "To what extent can root-cause labels and multi-step causal chains for retail "
     "stockouts be derived directly from operational records using the temporal "
     "characteristics of failure, and how closely do these derived labels agree with "
     "independent expert judgement?"],
    ["RQ2", "Does multi-hop reasoning over a temporally and statistically constrained causal "
     "knowledge graph identify root causes and reconstruct causal chains more accurately than "
     "a majority-class baseline, an unstructured language model, similarity-based retrieval, "
     "statistical association alone, and graph traversal without generative reasoning?"],
    ["RQ3", "To what degree are generated explanations grounded in verifiable graph evidence "
     "rather than fabricated, is stated confidence calibrated against actual accuracy, and does "
     "the system correctly withhold judgement on cases that cannot be attributed?"],
    ["RQ4", "Does causal structure learned from one set of retail locations and one time period "
     "remain valid when applied to locations and periods excluded from construction?"],
], [1.4 * cm, CONTENT_W - 1.4 * cm])

h3("Research question to objective mapping")
table([
    ["RQ", "Objective", "Method", "Experiment", "Expected evidence"],
    ["RQ1", "O2 Construct a derived ground-truth benchmark; O3 build a constrained causal graph",
     "Temporal attribution; blind annotation; constrained graph construction",
     "No run; validation analysis",
     "Label agreement, Cohen's kappa, edge-level precision and recall"],
    ["RQ2", "O4 Implement retrieval and constrained reasoning; O5 evaluate against baselines",
     "Multi-hop retrieval; paired comparison across six conditions",
     "EXP-00 to EXP-05",
     "Localisation accuracy, path F1, per depth band"],
    ["RQ3", "O6 Assess faithfulness, calibration and abstention",
     "Mandatory edge citation with automatic verification; calibration analysis",
     "All generative runs",
     "Grounding rate, expected calibration error, abstention precision and recall"],
    ["RQ4", "O6 Assess transferability",
     "Spatial and temporal hold-out; structural transfer",
     "EXP-06, EXP-07, EXP-08",
     "Performance change on unseen cities and unseen period"],
], [1.2 * cm, 4.0 * cm, 3.8 * cm, 2.8 * cm, CONTENT_W - 11.8 * cm], small=True)

h3("Objectives")
bullets([
    "<b>O1</b> Critically review existing work on generative AI, knowledge graphs, causal "
    "reasoning and root cause analysis in supply chain management.",
    "<b>O2</b> Develop and validate a method for deriving root-cause labels from the temporal "
    "characteristics of stockout events, and validate a stratified sample against blind expert "
    "annotation with reported inter-rater agreement.",
    "<b>O3</b> Construct a causal knowledge graph in which candidate relationships are filtered "
    "by temporal precedence, restricted by a declared ontology, and weighted by statistical "
    "association with correction for multiple comparisons.",
    "<b>O4</b> Develop a retrieval engine enumerating candidate causal paths backwards from an "
    "observed symptom, and a generative layer restricted to ranking, explanation and abstention.",
    "<b>O5</b> Evaluate against five comparison conditions that each remove one component, and "
    "conduct ablation studies.",
    "<b>O6</b> Measure explanation grounding, confidence calibration and abstention behaviour, "
    "and evaluate transfer to unseen locations, an unseen period, and a structurally distinct "
    "network.",
])

F.append(PageBreak())

# ============================================================ SECTION 8
h1("8. Methodology")

p("The study follows a quantitative experimental design. All claims are settled by "
  "measurement against a frozen benchmark under controlled conditions.")

h3("Central architecture")
pre("""                        Research question
                                |
                                v
                        Dataset selection
                                |
                                v
                         Data profiling
                                |
                                v
                     Preprocessing / cleaning
                                |
                                v
                    Ground-truth construction
                                |
                                v
                  Annotation and validation
                                |
                                v
            Feature engineering (entity-relative)
                                |
                                v
                 Causal graph construction
             temporal + ontological + statistical
                                |
                                v
                   Multi-hop path retrieval
                                |
                                v
              Constrained generative reasoning
                  rank | explain | abstain
                                |
                                v
                  Experimental comparison
             EXP-00 .. EXP-05, ablations, transfer
                                |
                                v
                  Statistical evaluation
                                |
                                v
                Explainability analysis
              counterfactual path ablation
                                |
                                v
                    Research findings
          RQ -> Objective -> Evidence -> Contribution""")

p("<b>Design invariant.</b> Every stage above the generative layer is deterministic "
  "and auditable. The language model never establishes causation; it ranks, narrates "
  "and abstains over structure produced by the graph. This responds directly to "
  "published concerns that language models produce causal-sounding text without "
  "genuine causal reasoning.")

for title, rows in [
    ("Stage 1 - Data acquisition and ingestion  [IMPLEMENTED]", [
        ("Objective", "Convert three heterogeneous sources into one typed event schema"),
        ("Input", "Source parquet and CSV files, unmodified"),
        ("Processing", "Explode 24-hour arrays; derive onset, duration, pre-onset rate, "
                       "restock flag; impute missing year in delivery timestamps; drop "
                       "wholly null columns; build the firm graph with cycle handling"),
        ("Method", "Vectorised batch processing, 250,000 records per batch"),
        ("Output", "Event records in a single canonical schema"),
        ("Validation", "Row counts; zero nulls in derived fields; derived stockout count "
                       "must reproduce the source counter exactly, or the build aborts"),
        ("Reproducibility", "Deterministic; no sampling at this stage"),
        ("Research relevance", "Prerequisite for all RQs"),
    ]),
    ("Stage 2 - Data profiling  [IMPLEMENTED]", [
        ("Objective", "Establish what the data contains before designing around it"),
        ("Input", "Event records"),
        ("Processing", "Structural, quality and distribution profiling as reported in Section 4"),
        ("Method", "Descriptive statistics, frequency analysis, group comparison"),
        ("Output", "Measured figures used throughout this document"),
        ("Validation", "Cross-checks against source columns"),
        ("Reproducibility", "Scripted; results recorded in Section 4 and Appendix A"),
        ("Research relevance", "Informs RQ1 and the scope refinement in Section 2"),
    ]),
    ("Stage 3 - Preprocessing and feature engineering  [PLANNED]", [
        ("Objective", "Express every feature as deviation from an entity's own history"),
        ("Input", "Event records"),
        ("Processing", "Per store-product and weekday standardisation with fallback to "
                       "entity level where cells are thin; city-level standardisation for weather"),
        ("Method", "Grouped standardisation with an explicit fitting mask"),
        ("Output", "Deviation features; absolute covariates retained for reporting only"),
        ("Validation", "Gate: deviation scores must separate the outcome classes. If group "
                       "means remain within approximately 0.2 of each other, the grouping is "
                       "wrong and must be corrected before proceeding"),
        ("Reproducibility", "Fitting mask is a required argument; no function may compute a "
                            "baseline over its full input by default"),
        ("Research relevance", "Directly follows from Finding 3; prerequisite for RQ2"),
    ]),
    ("Stage 4 - Ground-truth construction  [IMPLEMENTED]", [
        ("Objective", "Assign a root cause and causal chain to each disruption case"),
        ("Input", "Deviation features"),
        ("Processing", "Series-relative symptom filter; seven-class deterministic attribution; "
                       "chain expansion; hop counting"),
        ("Method", "Rule-based attribution using thresholds frozen in advance"),
        ("Output", "310,339 attributable cases; 41,400 ambiguous retained for abstention testing"),
        ("Validation", "Distribution checks; hand inspection of 50 cases; blind human "
                       "annotation of 200"),
        ("Reproducibility", "Thresholds in version-controlled configuration; no literals in code"),
        ("Research relevance", "RQ1; the principal contribution"),
    ]),
    ("Stage 5 - Annotation and agreement  [PLANNED]", [
        ("Objective", "Validate the derived labels against independent human judgement"),
        ("Input", "200-case evaluation set"),
        ("Processing", "Generate dossiers containing raw evidence only; two annotators label "
                       "independently; adjudicate disagreements"),
        ("Method", "Blind annotation; Cohen's kappa; third-party adjudication"),
        ("Output", "Validated labels; agreement statistic; per-class label accuracy"),
        ("Validation", "Ten-case pilot before scaling; dossier generator raises if any derived "
                       "field appears in an annotation packet"),
        ("Reproducibility", "Fixed sample, seeded; annotation instrument version-controlled"),
        ("Research relevance", "RQ1; establishes the performance ceiling for all later results"),
    ]),
    ("Stage 6 - Causal graph construction  [PLANNED]", [
        ("Objective", "Build a graph of statistically supported causal candidates"),
        ("Input", "Event records with deviation features"),
        ("Processing", "Three filters in order: temporal precedence, ontological admissibility, "
                       "statistical weighting"),
        ("Method", "Conditional lift stratified by city, weekday and category; Granger testing "
                   "where series length permits; Benjamini-Hochberg correction across all tests"),
        ("Output", "Weighted edges with confidence intervals, adjusted p-values and provenance, "
                   "stored in a graph database"),
        ("Validation", "Optional constraint-based structure discovery compared against the "
                       "declared ontology; disagreements are reported as findings"),
        ("Reproducibility", "Ontology published; alpha and correction method in configuration"),
        ("Research relevance", "RQ1, RQ2"),
    ]),
    ("Stage 7 - Retrieval and generative reasoning  [PLANNED]", [
        ("Objective", "Recover candidate causal paths and produce a grounded explanation"),
        ("Input", "Observed symptom; causal graph"),
        ("Processing", "Backward beam search with cycle protection and a fan-out cap; "
                       "language model ranks, explains and may abstain"),
        ("Method", "Beam search; structured output with mandatory edge citation; automatic "
                   "verification of every citation against the graph"),
        ("Output", "Ranked path, business-language narrative, confidence, or an abstention"),
        ("Validation", "Gate: retrieval recall must be measured before any prompt is written. "
                       "Below 0.50 the graph is wrong and the stage does not proceed"),
        ("Reproducibility", "Model version pinned; temperature zero; three fixed seeds"),
        ("Research relevance", "RQ2, RQ3"),
    ]),
    ("Stage 8 - Evaluation and explainability  [PLANNED]", [
        ("Objective", "Determine whether each component earns its place, and how far "
                      "explanations can be trusted"),
        ("Input", "All run outputs"),
        ("Processing", "Two-task evaluation with depth-banded reporting; paired statistical "
                       "testing; counterfactual path ablation"),
        ("Method", "McNemar, Cochran's Q, Wilcoxon signed-rank, Friedman with Nemenyi "
                   "post-hoc, bootstrap confidence intervals, Holm-Bonferroni correction"),
        ("Output", "Comparison tables with confidence intervals; ablation grid; failure taxonomy"),
        ("Validation", "Every headline figure reported as mean with 95% interval; three seeds "
                       "with variance reported"),
        ("Reproducibility", "Every result row carries commit hash, configuration hash, model "
                            "version and seed"),
        ("Research relevance", "RQ2, RQ3, RQ4"),
    ]),
]:
    h3(title)
    table([["Element", "Detail"]] + [[a, b] for a, b in rows],
          [3.4 * cm, CONTENT_W - 3.4 * cm], small=True)

F.append(PageBreak())

# ============================================================ SECTION 9
h1("9. Experimental Design")

h3("9.1 Experimental objectives")
p("The programme is designed so that each condition removes exactly one component, "
  "making it possible to attribute any difference in performance to that component "
  "rather than to the system as a whole. It is also designed so that a null result "
  "remains reportable: if the generative layer adds nothing over graph traversal, "
  "that is a finding, and the design will detect it.")

p("<b>Design type.</b> Within-subjects controlled comparison. Every condition is "
  "evaluated on the identical frozen evaluation set, permitting paired statistical "
  "testing and ensuring differences cannot be attributed to sample variation.")

h3("9.2 Experiment groups")
table([
    ["Group", "Purpose"],
    ["A - Floor", "Establish the performance level achievable without using the data at all"],
    ["B - Structure", "Determine whether the causal graph contributes over unstructured and "
     "similarity-based approaches"],
    ["C - Reasoning", "Determine whether generative reasoning contributes over statistical "
     "association and mechanical traversal"],
    ["D - Transfer", "Determine whether learned structure holds in unseen locations, an unseen "
     "period, and a structurally different network"],
    ["E - Ablation", "Determine which internal components contribute measurably"],
], [3.0 * cm, CONTENT_W - 3.0 * cm])

h3("9.3 Experiment matrix")
p("Two evaluation tasks are reported separately, because chain depth varies. Task A "
  "covers all 200 evaluation cases; Task B covers the 125 cases with chains of three "
  "or more hops.")

table([
    ["ID", "Grp", "Graph", "LLM", "Configuration", "Seeds", "Purpose"],
    ["EXP-00", "A", "No", "No", "Majority class", "1", "Floor: 17.50% Task A, 28.00% Task B"],
    ["EXP-01", "B", "No", "Yes", "Raw records in prompt", "3", "Value of structure"],
    ["EXP-02", "B", "No", "Yes", "Embedding retrieval, top 5", "3", "Structure versus similarity"],
    ["EXP-03", "C", "Yes", "No", "Highest-lift incoming edge", "1", "Value of generative reasoning"],
    ["EXP-04", "C", "Yes", "No", "Maximum-weight path", "1", "Reasoning versus mechanical selection"],
    ["EXP-05", "B/C", "Yes", "Yes", "Full framework", "3", "**The proposed system**"],
    ["EXP-06", "D", "Yes", "Yes", "Graph from 12 cities", "3", "Transfer to unseen locations"],
    ["EXP-07", "D", "Yes", "Yes", "Graph from days 1 to 60", "3", "Stability over time"],
    ["EXP-08", "D", "Yes", "Yes", "Supplier network, injected shock", "3", "Structural transfer"],
    ["ABL-01", "E", "Yes", "Yes", "Hop budget 1", "3", "**Is multi-hop necessary at all**"],
    ["ABL-02", "E", "Yes", "Yes", "Hop budget 2", "3", "Required depth"],
    ["ABL-03", "E", "Yes", "Yes", "Hop budget 3", "3", "Required depth"],
    ["ABL-04", "E", "Yes", "Yes", "Temporal filter disabled", "3", "Value of precedence"],
    ["ABL-05", "E", "Yes", "Yes", "Ontology disabled", "3", "Value of the domain prior"],
    ["ABL-06", "E", "Yes", "Yes", "Uniform edge weights", "3", "Value of significance testing"],
    ["ABL-07", "E", "Yes", "Yes", "Abstention disabled", "3", "Cost of forcing an answer"],
    ["ABL-08", "E", "Yes", "Yes", "Local 7B model", "3", "Sufficiency of a small model"],
    ["ABL-09a", "E", "Yes", "Yes", "Beam width 5", "1", "Search breadth"],
    ["ABL-09b", "E", "Yes", "Yes", "Beam width 50", "1", "Search breadth"],
], [1.5 * cm, 0.9 * cm, 1.1 * cm, 0.9 * cm, 4.0 * cm, 1.0 * cm, CONTENT_W - 9.4 * cm],
    small=True)

h3("9.4 Number of experiments")
p("The count is stated precisely to avoid ambiguity. There are <b>19 experiment "
  "configurations</b>. Sixteen carry unique experiment identifiers EXP-00 to EXP-08 "
  "and ABL-01 to ABL-08; the beam-width ablation is split into two configurations, "
  "ABL-09a and ABL-09b, because each tests a different value. Multiplying "
  "configurations by their seed counts gives <b>47 individual runs</b>.")

table([
    ["Group", "Configurations", "Runs"],
    ["Comparison conditions EXP-00 to EXP-05", "6", "12"],
    ["Transfer conditions EXP-06 to EXP-08", "3", "9"],
    ["Ablations ABL-01 to ABL-08", "8", "24"],
    ["Beam ablation ABL-09a and ABL-09b", "2", "2"],
    ["**Total**", "**19**", "**47**"],
], [8.0 * cm, 4.0 * cm, CONTENT_W - 12.0 * cm], align_right=(1, 2))

h3("9.5 Evaluation metrics")
table([
    ["Task A - localisation", "Accuracy at rank 1 and 3; macro F1; per-class precision, "
     "recall and F1"],
    ["Task B - chain reconstruction", "Path precision, recall, F1 and F2; exact match; "
     "directional accuracy; hop completeness"],
    ["Faithfulness", "Grounding rate, that is the proportion of cited edges that exist in "
     "the graph; count of fabricated citations"],
    ["Self-assessment", "Abstention precision and recall; expected calibration error"],
    ["Retrieval", "Recall at k, reported with and without the fan-out cap"],
    ["Efficiency", "Latency, token consumption, estimated cost"],
    ["Human", "Blind plausibility rating with inter-rater agreement"],
], [4.6 * cm, CONTENT_W - 4.6 * cm], header=False)

h3("9.6 Statistical analysis and power")
p("Paired comparison throughout, since all conditions see identical cases. McNemar's "
  "test for binary outcomes between two conditions; Cochran's Q across all "
  "conditions; Wilcoxon signed-rank for continuous per-case measures; Friedman with "
  "Nemenyi post-hoc for multiple comparison; bootstrap percentile confidence "
  "intervals; Holm-Bonferroni correction across the baseline comparisons.")

table([
    ["Comparison", "n", "Detectable effect at 80% power"],
    ["Task A", "200", "d approximately 0.28"],
    ["Task B", "125", "d approximately 0.36"],
    ["Spatial hold-out (EXP-06)", "65", "d approximately 0.49"],
    ["Temporal hold-out (EXP-07)", "40", "d approximately 0.63"],
], [6.0 * cm, 2.0 * cm, CONTENT_W - 8.0 * cm], align_right=(1,))

p("<b>This is stated openly rather than discovered later.</b> Differences between the "
  "proposed system and the naive baselines should be clearly measurable. Differences "
  "between the proposed system and graph traversal alone will only reach significance "
  "if substantial. The transfer conditions are underpowered for significance testing "
  "and their results will be reported as descriptive, with confidence intervals and an "
  "explicit statement to that effect.")

F.append(PageBreak())

# ============================================================ SECTION 10
h1("10. Novelty and Contributions")

p("Contributions are classified to prevent overclaiming before experiments are "
  "complete. <b>Established</b> denotes a result already measured. <b>Proposed</b> "
  "denotes a contribution whose method is defined and implemented but whose value "
  "depends on results not yet obtained. <b>Potential</b> denotes a contribution "
  "contingent on an outcome that may not occur.")

items = [
    ("Novelty 1 - Root-cause labels derived from failure timing",
     "Established",
     "Root causes for stockouts are derived from the hour at which the stockout begins, "
     "rather than assigned by hand.",
     "Comparable studies hand-label a few hundred cases, use proprietary data, or generate "
     "synthetic scenarios.",
     "310,339 cases labelled deterministically from a public dataset, with human annotation "
     "reserved for validating a stratified sample of 200.",
     "Measured bimodal onset distribution; 64.71% versus 35.29% split of opening stockouts.",
     "Agreement between derived labels and blind human annotation, reported per class and "
     "per period.",
     "A reproducible benchmark where none currently exists."),
    ("Novelty 2 - The censored-demand loop as a diagnostic target",
     "Proposed",
     "A self-reinforcing loop in which a stockout suppresses recorded demand, depressing "
     "subsequent replenishment, is treated as a chain to be traced and explained.",
     "Censored demand is studied as a forecasting correction problem.",
     "Frames it as a six-hop causal chain that a diagnostic system must recover.",
     "11,303 instances measured across 875 stores and all 18 cities.",
     "Task B performance on the feedback stratum specifically.",
     "A new problem formulation, and a hard test case for multi-hop reasoning."),
    ("Novelty 3 - A language model that explains but does not infer causation",
     "Proposed",
     "Causal structure comes from temporal ordering and statistical testing; the model "
     "ranks, narrates and abstains.",
     "Applications typically ask the model to identify causes directly.",
     "Constrains the model's role and measures what it contributes, including the case "
     "where it contributes nothing.",
     "Architecture implemented; ontology and constraints defined.",
     "EXP-05 against EXP-04, including the near-tie subset where statistical evidence "
     "is ambiguous.",
     "A design response to published concerns about causal reasoning in language models."),
    ("Novelty 4 - Fabrication made measurable",
     "Proposed",
     "Every generated claim must cite a specific graph edge; citations are verified "
     "automatically.",
     "Accuracy is reported; whether the explanation is grounded is rarely measured.",
     "Reports the proportion of citations that refer to edges which do not exist.",
     "Verification implemented and unit-tested.",
     "Grounding rate across all generative conditions.",
     "A safety measure for any organisation considering such systems."),
    ("Novelty 5 - Explicit abstention",
     "Proposed",
     "The system may return insufficient evidence rather than a diagnosis.",
     "Most systems always produce an answer.",
     "Retains 41,400 unattributable cases deliberately and evaluates whether the system "
     "stays silent on them.",
     "Ambiguous class measured and retained.",
     "Abstention precision and recall; comparison against ABL-07 where abstention is disabled.",
     "Directs limited human attention where it is needed."),
    ("Novelty 6 - Transfer across locations and time",
     "Potential",
     "Tests whether learned causal structure holds in cities and a period excluded from "
     "construction.",
     "Evaluation is typically on a random hold-out from the same period and locations.",
     "Holds out entire cities and an entire month.",
     "Data supports both designs; splits pre-registered.",
     "EXP-06 and EXP-07 against the main condition.",
     "Evidence on whether such systems require periodic revalidation."),
]

for title, strength, whatnew, existing, diff, evidence, test, contrib in items:
    h3(title)
    table([
        ["Element", "Detail"],
        ["Classification", f"**{strength} contribution**"],
        ["What is new", whatnew],
        ["What existing work does", existing],
        ["What this study does differently", diff],
        ["Evidence available now", evidence],
        ["How it will be tested", test],
        ["Expected contribution", contrib],
    ], [4.4 * cm, CONTENT_W - 4.4 * cm], small=True)

p("<b>Statement on claim strength.</b> Novelty 1 rests on measured evidence and is "
  "stated as established. Novelties 2 to 5 have defined methods and implemented "
  "components but their value depends on results not yet obtained. Novelty 6 is "
  "contingent: if structure proves stable, the finding is weaker though still "
  "reportable. Claims that no prior work has done something require systematic "
  "literature verification, which is outstanding, and until completed such phrasing "
  "is avoided in favour of statements about the literature reviewed.", NOTE)

F.append(PageBreak())

# ============================================================ PART D
p("Part D", PART)
h1("11. Current Coding Status")

h3("Repository structure")
pre("""Ruchikka/
  config/                 frozen thresholds, ontology, model, 19 experiment configs
    experiments/
  data/
    interim/              typed event records
    processed/            gold_200.parquet, manifest
    annotation/           dossiers, responses
  datasets/               raw sources, never modified
  src/
    core/                 schema, config loading, leakage assertions
    ingest/               three source loaders
    baselines/            entity-relative deviation engine
    labeling/             symptom, attribution, chains, sampling
    annotation/           dossier generation, agreement
    graph/                construction, weighting, storage
    retrieval/            beam traversal
    reasoning/            prompts, client, grounding verification
    evaluation/           metrics, harness
    runner/               experiment execution
    reporting/            statistics, tables, figures
  tests/                  33 passing
  results/                raw, metrics, tables, figures
  docs/                   full methodology documentation""")

h3("Component status")
table([
    ["Component", "Status", "Evidence", "Remaining work"],
    ["Repository and configuration", "**Complete**",
     "23 configuration files; all parse", "None"],
    ["Data profiling", "**Complete**",
     "All figures in Sections 4 to 6", "None"],
    ["Ground-truth derivation", "**Complete**",
     "build_gold_200.py; 310,339 cases labelled", "Human validation"],
    ["Evaluation set", "**Complete and frozen**",
     "200 cases; hash bfeb38a57954b3db; 9 assertions pass", "None"],
    ["Leakage assertions", "**Complete**", "Unit-tested; raise on violation", "None"],
    ["Automated tests", "**Complete**", "33 passing", "Extend as modules land"],
    ["Pre-registration", "**Complete**", "D-001 to D-012 recorded", "None"],
    ["Ingest modules", "In progress", "Interfaces defined", "Implementation"],
    ["Baseline engine", "In progress", "Interface and guard in place", "Implementation"],
    ["Annotation instrument", "In progress", "Forbidden-field guard tested", "Dossier generation"],
    ["Causal graph", "Planned", "Ontology declared", "Full implementation"],
    ["Retrieval engine", "Planned", "Interface defined", "Full implementation"],
    ["Generative layer", "Planned", "Schema and grounding check defined", "Full implementation"],
    ["Evaluation harness", "Planned", "Metric sets defined", "Full implementation"],
    ["Statistical analysis", "Planned", "Tests selected", "Full implementation"],
], [4.6 * cm, 3.0 * cm, 4.6 * cm, CONTENT_W - 12.2 * cm], small=True)

h3("Verification of the evaluation set")
p("The evaluation set is frozen and its hash recorded. A test in the automated suite "
  "fails if the file changes. Nine assertions were checked at build time and all "
  "passed: exactly 200 cases; unique identifiers; strata matching the declared plan; "
  "at least 40 cases from the held-out month; no ambiguous cases; all cases "
  "disruption-grade; Task B corpus of at least 100; no null arrays; all feedback "
  "cases carrying six hops.")

F.append(PageBreak())

# ============================================================ SECTION 12
h1("12. Ten-Week Implementation Plan")

table([
    ["Week", "Coding", "Research", "Deliverable", "Gate"],
    ["W0", "Environment, repository, configuration, assertions",
     "Scope freeze; ethics confirmation", "Reproducible setup", "Gate 0"],
    ["W1", "Ingest modules; deviation engine",
     "Validate that deviation separates classes", "Typed event records", ""],
    ["W2", "Symptom filter; attribution; chain construction",
     "Hand-check 50 derived labels", "Labelled corpus", "**Gate 1**"],
    ["W3", "Graph construction; dossier generation",
     "Ten-case annotation pilot; launch annotation", "Queryable graph", ""],
    ["W4", "Retrieval engine; recall measurement",
     "Assess retrievability before prompting", "Retrieval recall figure", "**Gate 2**"],
    ["W5", "Generative layer; grounding verification",
     "One case end to end", "Working pipeline", ""],
    ["W6", "Evaluation harness; EXP-00, 03, 04",
     "Freeze annotations; compute agreement", "Deterministic results", ""],
    ["W7", "EXP-01, 02, 05; ablations; transfers",
     "Statistical comparison", "Results with intervals", "**Gate 3**"],
    ["W8", "Explainability; figures",
     "Error analysis and failure taxonomy", "Results chapter", ""],
    ["W9", "Final analysis", "Writing, revision, reference audit",
     "Submitted thesis", ""],
], [1.2 * cm, 4.2 * cm, 4.2 * cm, 3.2 * cm, CONTENT_W - 12.8 * cm], small=True)

h3("Gate criteria and fallbacks")
p("Each gate has a numeric pass criterion and a fallback declared in advance. The "
  "purpose of declaring fallbacks beforehand is to remove the temptation to adjust "
  "the method until a desired result appears.")

table([
    ["Gate", "Question", "Pass criterion", "Declared fallback"],
    ["Gate 1<br/>Week 2", "Does usable ground truth exist?",
     "Disruption rate 5 to 10%; ambiguous share 10 to 25%; no class below 5%; hand-check "
     "agreement at least 40 of 50",
     "Stop and correct the derivation. Nothing downstream is worth attempting without it"],
    ["Gate 2<br/>Week 4", "Is the correct path retrievable?",
     "Recall at 10 above 0.80 proceeds; 0.50 to 0.80 requires widening the search; below "
     "0.50 fails",
     "Reduce the maximum chain length to three hops and state the restriction explicitly "
     "in the thesis"],
    ["Gate 3<br/>Week 7", "Do results exist?",
     "EXP-00 to EXP-05 complete at three seeds with confidence intervals",
     "Drop ablations before baselines; drop EXP-08 before EXP-06. The comparison "
     "conditions are never dropped"],
], [2.2 * cm, 3.2 * cm, 5.0 * cm, CONTENT_W - 10.4 * cm], small=True)

p("<b>A further commitment.</b> If the proposed system does not exceed the "
  "performance floor, or does not exceed graph traversal alone, the method will not "
  "be tuned until a favourable result appears. The result will be reported, and the "
  "thesis will analyse why. This commitment is recorded here, before any experiment "
  "has been run, so that it cannot be revisited afterwards.")

F.append(PageBreak())

# ============================================================ SECTION 13
h1("13. Resources, Budget and Risks")

h3("Hardware")
table([
    ["Component", "Specification", "Sufficiency"],
    ["CPU", "Multicore x86-64", "Adequate; profiling of 4.5M records completes in 30 seconds"],
    ["RAM", "32 GB", "Adequate; batch processing avoids full materialisation"],
    ["GPU", "NVIDIA, 8 GB VRAM", "Sufficient only for a quantised 7B model, used as an "
     "ablation arm. Headline results use a hosted model"],
    ["Storage", "512 GB SSD", "Adequate"],
    ["Environment", "Windows 11; Docker for the graph database", "Adequate"],
], [2.8 * cm, 4.6 * cm, CONTENT_W - 7.4 * cm], small=True)

h3("Software")
p("Python 3.12 with pinned versions throughout. Core libraries: pandas, PyArrow, "
  "NumPy, SciPy, statsmodels, scikit-learn, NetworkX, Neo4j driver, causal-learn. "
  "Generative layer: Anthropic SDK. Baseline comparison: sentence-transformers and "
  "FAISS. Analysis and reporting: Matplotlib, seaborn. Testing: pytest. Version "
  "control: Git. All versions are pinned in the requirements file, which is part of "
  "the reproducibility record.")

h3("API budget")
p("The figures below are <b>estimates, not confirmed costs</b>. Token consumption "
  "per call is estimated at approximately 3,500 including prompt and completion, "
  "which will be refined once the prompt is finalised. A further 25 to 30% should be "
  "allowed for development iteration.")

table([
    ["Tier", "Experiments", "Runs", "Estimated calls", "Estimated tokens", "Coverage"],
    ["Tier 1", "7", "15", "2,400", "approx. 8.4M",
     "Minimum defensible: answers RQ2 and RQ3, includes the decisive single-hop ablation"],
    ["Tier 2", "9", "21", "2,721", "approx. 9.5M", "Adds transfer conditions for RQ4"],
    ["Tier 3", "15", "27", "3,921", "approx. 13.7M",
     "Adds component ablations at a single seed"],
    ["Tier 4", "19", "47", "7,021", "approx. 24.6M", "Full registry at three seeds"],
], [1.6 * cm, 2.0 * cm, 1.4 * cm, 2.4 * cm, 2.6 * cm, CONTENT_W - 10.0 * cm], small=True)

p("Three of the six comparison conditions require no generative calls at all, since "
  "they are deterministic. Tier selection is one of the decisions on which "
  "supervisory preference is requested.")

h3("Risk register")
table([
    ["Risk", "Prob.", "Impact", "Mitigation", "Fallback"],
    ["Derived labels disagree substantially with human annotation", "Medium", "High",
     "Ten-case pilot; hand-check of 50 at Gate 1",
     "Report the agreement rate as a finding; characterise where the rule breaks. The rule is "
     "not tuned to match"],
    ["Annotation not completed in time", "Medium", "High",
     "Launch in Week 3; supervisor as second annotator avoids recruitment delay",
     "Reduce to 120 cases and report the reduced sample and its effect on intervals"],
    ["Retrieval fails to recover correct paths", "Medium", "High",
     "Measured at Gate 2 before any prompting",
     "Reduce maximum chain length to three hops and state the restriction"],
    ["Generative layer adds nothing over traversal", "Medium", "Medium",
     "Near-tie subset isolates where it should contribute",
     "Report as a null result with analysis. The design anticipates this outcome"],
    ["API cost exceeds budget", "Medium", "Medium",
     "Tiered execution; deterministic conditions cost nothing",
     "Drop to a lower tier; reduce ablations to a single seed"],
    ["Local model insufficient for reasoning", "High", "Low",
     "Hosted model used for headline results",
     "Report the local model as an ablation finding rather than a limitation"],
    ["Transfer conditions underpowered", "High", "Low",
     "Acknowledged in advance; Section 9.6",
     "Report descriptively with intervals and an explicit statement"],
], [3.4 * cm, 1.3 * cm, 1.3 * cm, 4.0 * cm, CONTENT_W - 10.0 * cm], small=True)

F.append(PageBreak())

# ============================================================ PART E
p("Part E", PART)
h1("14. Pre-Registration Record")

p("Every design parameter was fixed before any model was executed. The purpose is to "
  "demonstrate that results, when they arrive, were not obtained by adjusting the "
  "method until a favourable outcome appeared. The full record with rationale and "
  "supporting evidence is maintained in the project repository.")

table([
    ["ID", "Decision", "Value", "Basis"],
    ["D-001", "Attribution thresholds",
     "Surge 1.0 standard deviations; chronic frequency 0.3; weather 1.0",
     "Sensitivity analysis across 12 configurations against criteria declared beforehand; "
     "8 passed; one standard deviation selected as the conventional operationalisation"],
    ["D-002", "Opening-stockout class split",
     "Two classes: failed and late replenishment",
     "35.29% of opening stockouts are restocked later the same day"],
    ["D-003", "Two evaluation tasks",
     "Task A 310,339 cases; Task B 150,423 cases",
     "51.53% of chains are two hops or fewer; a single figure would overstate multi-hop "
     "performance"],
    ["D-004", "Gold and silver roles", "Superseded by D-007", "Superseded"],
    ["D-005", "Leakage discipline",
     "Explicit fitting mask required; no full-input default",
     "Baselines and edge weights were being fitted on data including the test cases"],
    ["D-006", "Near-tie threshold", "Weight difference below 0.10",
     "Makes testable the claim that generative reasoning helps where statistical evidence "
     "is ambiguous"],
    ["D-007", "Evaluation scale",
     "200 cases stratified by class and depth",
     "Annotation effort is the binding constraint at approximately 53 hours"],
    ["D-008", "Chronic understock treatment",
     "Operational state, excluded from chain reconstruction",
     "Defined by stockout history while the symptom is a stockout; one-hop attribution only"],
    ["D-009", "Annotation arrangement",
     "Second annotator is the supervisor; ten-case pilot in Week 3",
     "Research personnel rather than recruited participants, removing the longest-lead "
     "dependency"],
    ["D-010", "Drift versus label noise",
     "At least 40 evaluation cases from the held-out month",
     "A performance drop can only be attributed to drift if label accuracy is stable across "
     "periods"],
    ["D-011", "Retrieval fan-out cap", "50 highest-weighted incoming edges per node",
     "City-level context nodes connect to thousands of store-level nodes"],
    ["D-012", "Trading window", "Hours 6 to 21, with an enforcing assertion",
     "The source counter covers 16 hours, not 17; the error produced spurious restock "
     "detections"],
], [1.4 * cm, 3.4 * cm, 4.2 * cm, CONTENT_W - 9.0 * cm], small=True)

F.append(PageBreak())

# ============================================================ SECTION 15
h1("15. Decisions Requiring Supervisor Input")

h3("A. Approval required")
table([
    ["Decision", "Current plan", "Reason", "Consequence if changed"],
    ["Scope refinement", "One primary dataset; agentic and corrective-action components moved "
     "to future work",
     "The three datasets cannot be joined; the removed components have no evaluation criterion",
     "Reinstating either component would require an evaluation instrument and would not fit "
     "the timeframe"],
    ["Dataset selection", "FreshRetailNet-50K as primary; supplier network retained; delivery "
     "dataset contingent",
     "Scored 29 of 30 with no non-negotiable failures",
     "Selecting a different primary would invalidate the ground-truth method, which depends "
     "on hourly resolution"],
    ["Ground-truth definition", "Onset-hour attribution across seven classes",
     "Bimodal onset distribution measured across 4.5M records",
     "An alternative definition would require rebuilding the evaluation set and repeating "
     "annotation"],
    ["Experimental design", "Two tasks; 19 configurations; 47 runs",
     "Chain depth varies; a single figure would overstate multi-hop performance",
     "Reverting to a single task would weaken the multi-hop claim"],
], [3.0 * cm, 4.0 * cm, 4.2 * cm, CONTENT_W - 11.2 * cm], small=True)

h3("B. Confirmation required")
table([
    ["Item", "Current position", "What is requested"],
    ["Ethics position", "Using the supervisor as second annotator is expected to fall outside "
     "human-subjects review, since research personnel are not participants",
     "Confirmation in writing from the institution's ethics office, obtained in Week 0"],
    ["**Annotator time**",
     "**Two annotators label 200 cases independently at approximately 8 minutes each, then "
     "adjudicate. This is approximately 26 hours of supervisor time across Weeks 3 to 6**",
     "**Confirmation of availability. If unavailable, an alternative second annotator must be "
     "identified in Week 0, which may trigger an ethics review of 3 to 4 weeks**"],
    ["Annotation procedure", "Blind annotation from raw evidence only; ten-case pilot before "
     "scaling; Cohen's kappa reported; third-party adjudication",
     "Confirmation that the procedure is acceptable, and identification of an adjudicator"],
    ["Statistical strategy", "Paired testing with Holm-Bonferroni correction; bootstrap "
     "intervals; three seeds",
     "Confirmation that this is appropriate for the discipline"],
], [3.0 * cm, 6.4 * cm, CONTENT_W - 9.4 * cm], small=True)

h3("C. Preference requested")
table([
    ["Item", "Options", "Recommendation"],
    ["Experimental tier", "Tier 1 (15 runs) to Tier 4 (47 runs)",
     "Tier 3. Ablations are directional comparisons rather than headline results, so a single "
     "seed is defensible once seed variance is known from the main condition"],
    ["Delivery dataset", "Retain as contingent, or drop entirely",
     "Retain as contingent. It fails the multi-hop criterion, so it would be a demonstration "
     "of portability rather than a result"],
    ["Optional robustness work", "Cost-weighted scoring; confidence-coverage curve",
     "Include only if ahead of schedule at Week 8"],
    ["Explainability depth", "Counterfactual path ablation on all cases, or a sample",
     "A stratified sample of 50 cases, sufficient to characterise which chain steps carry "
     "the diagnosis"],
], [3.0 * cm, 4.6 * cm, CONTENT_W - 7.6 * cm], small=True)

sp(6)
hr(0.6)
sp(6)
p("<b>Most time-critical item.</b> The annotation arrangement in section B has the "
  "longest lead time of anything in this plan. Every result from Week 6 onwards "
  "depends on the evaluation set being annotated. If an external annotator becomes "
  "necessary, ethics approval may take three to four weeks, which the schedule "
  "cannot absorb. Confirmation in Week 0 is requested.", NOTE)

F.append(PageBreak())

# ============================================================ APPENDIX A
h1("Appendix A - Full Dataset Statistics")

h3("A.1 Primary dataset structure")
table([
    ["Measure", "Value"],
    ["Records", "4,500,000"],
    ["Columns", "19"],
    ["Date range", "2024-03-28 to 2024-06-25"],
    ["Days", "90"],
    ["Cities", "18"],
    ["Stores", "898"],
    ["Products", "865"],
    ["Records containing any stockout", "1,992,006 (44.3%)"],
    ["Mean stockout hours per record", "3.18"],
    ["Maximum stockout hours per record", "16"],
    ["Disruption-grade records", "351,739 (7.82%)"],
    ["Attributable records", "310,339"],
    ["Ambiguous records", "41,400 (11.77%)"],
], [7.6 * cm, CONTENT_W - 7.6 * cm])

h3("A.2 Class distribution and sampling pools")
table([
    ["Class", "Population", "Share", "Sampling pool", "Gold cases"],
    ["REPLENISHMENT_FAILURE", "82,683", "23.51%", "73,140", "25"],
    ["CHRONIC_UNDERSTOCK", "71,308", "20.27%", "71,308", "25"],
    ["DEMAND_SURGE_PROMO", "69,613", "19.79%", "69,613", "35"],
    ["DEMAND_SURGE_UNEXPLAINED", "46,324", "13.17%", "46,324", "35"],
    ["AMBIGUOUS", "41,400", "11.77%", "not sampled", "0"],
    ["DEMAND_SURGE_WEATHER", "23,183", "6.59%", "23,183", "35"],
    ["LATE_REPLENISHMENT", "17,228", "4.90%", "15,468", "25"],
    ["FEEDBACK_LOOP (subset)", "11,303", "3.64%", "11,303", "20"],
    ["**Total gold**", "", "", "", "**200**"],
], [4.6 * cm, 2.4 * cm, 1.8 * cm, 2.6 * cm, CONTENT_W - 11.4 * cm],
    align_right=(1, 2, 3, 4), small=True)
p("Sampling pools for the two replenishment classes exclude cases belonging to the "
  "feedback stratum, which is sampled separately so that Task B remains viable.", SMALL)

h3("A.3 Evaluation set properties")
table([
    ["Measure", "Value"],
    ["Cases", "200"],
    ["Columns", "36"],
    ["Task A corpus", "200 (floor 17.50%)"],
    ["Task B corpus", "125 (floor 28.00%)"],
    ["Cases from held-out month", "40"],
    ["Cities represented", "16"],
    ["Stores represented", "168"],
    ["Date range", "2024-03-28 to 2024-06-25"],
    ["Mean stockout duration", "12.47 hours"],
    ["Verification hash", "bfeb38a57954b3db"],
    ["Random seed", "42"],
], [7.6 * cm, CONTENT_W - 7.6 * cm])

h3("A.4 Secondary datasets")
table([
    ["Measure", "LaDe", "Supplier network"],
    ["Records", "472,419 orders", "17,474 edges"],
    ["Entities", "1,870 couriers; 134 stations; 23,659 areas", "6,495 firms"],
    ["Period", "15 days", "None"],
    ["Median delivery duration", "93 minutes", "n/a"],
    ["90th percentile duration", "288 minutes", "n/a"],
    ["Usable records", "465,384 (98.5%)", "17,341 directed edges"],
    ["Firms in both roles", "n/a", "1,154"],
    ["Nodes with three-hop reach", "n/a", "1,117"],
    ["Fatal data issues", "Two coordinate columns wholly null; no year in timestamps",
     "Two relationship columns constant; no timestamps"],
], [4.2 * cm, 5.6 * cm, CONTENT_W - 9.8 * cm], small=True)

F.append(PageBreak())

# ============================================================ APPENDIX B
h1("Appendix B - Complete Experiment Registry")

table([
    ["ID", "Config file", "Corpus", "Model", "Key parameters", "Seeds", "Primary metric"],
    ["EXP-00", "exp_00.yaml", "Gold 200", "None", "Majority class", "42", "Accuracy at 1"],
    ["EXP-01", "exp_01.yaml", "Gold 200", "Hosted", "No graph; raw records", "42, 43, 44",
     "Accuracy at 1; grounding"],
    ["EXP-02", "exp_02.yaml", "Gold 200", "Hosted", "Embeddings; top 5", "42, 43, 44",
     "Accuracy at 1; grounding"],
    ["EXP-03", "exp_03.yaml", "Gold 200", "None", "Highest-lift edge", "42", "Accuracy at 1"],
    ["EXP-04", "exp_04.yaml", "Gold 200", "None", "Max-weight path; 5 hops", "42",
     "Accuracy at 1; path F1"],
    ["EXP-05", "exp_05.yaml", "Gold 200", "Hosted",
     "5 hops; beam 20; fan-out 50; abstention on", "42, 43, 44", "All"],
    ["EXP-06", "exp_06.yaml", "Gold subset 65", "Hosted", "Graph from cities 0 to 11",
     "42, 43, 44", "Accuracy at 1; path F1"],
    ["EXP-07", "exp_07.yaml", "Gold subset 40", "Hosted", "Graph from days 1 to 60",
     "42, 43, 44", "Accuracy at 1; path F1"],
    ["EXP-08", "exp_08.yaml", "Supplier 100", "Hosted", "Injected shock; 4 tiers",
     "42, 43, 44", "Path F1"],
    ["ABL-01", "abl_01.yaml", "Gold 200", "Hosted", "Hop budget 1", "42, 43, 44",
     "Accuracy at 1 by task"],
    ["ABL-02", "abl_02.yaml", "Gold 200", "Hosted", "Hop budget 2", "42, 43, 44",
     "Accuracy at 1 by task"],
    ["ABL-03", "abl_03.yaml", "Gold 200", "Hosted", "Hop budget 3", "42, 43, 44",
     "Accuracy at 1 by task"],
    ["ABL-04", "abl_04.yaml", "Gold 200", "Hosted", "Temporal filter off", "42, 43, 44",
     "Accuracy at 1"],
    ["ABL-05", "abl_05.yaml", "Gold 200", "Hosted", "Ontology off", "42, 43, 44",
     "Accuracy at 1"],
    ["ABL-06", "abl_06.yaml", "Gold 200", "Hosted", "Uniform weights", "42, 43, 44",
     "Accuracy at 1"],
    ["ABL-07", "abl_07.yaml", "Gold 200", "Hosted", "Abstention off", "42, 43, 44",
     "Abstention metrics"],
    ["ABL-08", "abl_08.yaml", "Gold 200", "Local 7B", "As EXP-05", "42, 43, 44",
     "Accuracy at 1; grounding"],
    ["ABL-09a", "abl_09a.yaml", "Gold 200", "Hosted", "Beam 5", "42", "Recall at k"],
    ["ABL-09b", "abl_09b.yaml", "Gold 200", "Hosted", "Beam 50", "42", "Recall at k"],
], [1.5 * cm, 2.0 * cm, 2.0 * cm, 1.5 * cm, 3.6 * cm, 1.8 * cm, CONTENT_W - 12.4 * cm],
    small=True)

p("Controlled across all runs: evaluation set, temperature zero, pinned model "
  "version, prompt template version, frozen thresholds, ontology, near-tie threshold "
  "of 0.10, fan-out cap of 50. Every result row records the commit hash, "
  "configuration hash, model version, seed and timestamp.", SMALL)

h3("Result schema")
p("One row per case, per run, per seed. All tables and figures are generated from "
  "this file; no figure is produced from manually entered values.", SMALL)
pre("""provenance   exp_id, seed, git_commit, config_hash, model_version, timestamp
case         case_id, store_id, product_id, date, city_id, true_label,
             true_hops, task, near_tie, in_holdout_month
prediction   pred_label, pred_verdict, pred_confidence, pred_path,
             pred_edge_ids, narrative
correctness  correct_at1, correct_at3, path_precision, path_recall,
             path_f1, exact_match, directional_accuracy, hop_completeness
faithfulness grounding_rate, n_hallucinated_edges
retrieval    retrieval_hit_at10, n_candidate_paths, top1_weight, top2_weight
efficiency   latency_s, prompt_tokens, completion_tokens, cost_usd
failure      error""")

F.append(PageBreak())

# ============================================================ APPENDIX C
h1("Appendix C - Repository and Reproducibility")

h3("C.1 Configuration inventory")
table([
    ["File", "Contents", "Mutability"],
    ["config/thresholds.yaml", "Attribution thresholds, task corpora, floors, gold strata, "
     "leakage rules", "Frozen 25 September 2026"],
    ["config/ontology.yaml", "12 permitted edge types, 4 explicitly forbidden, 7 root "
     "candidates", "Frozen at Week 3"],
    ["config/model.yaml", "Model identifier, temperature, token limits, seeds, retry policy",
     "Frozen at Week 5"],
    ["config/paths.yaml", "All input and output locations", "Mutable"],
    ["config/experiments/", "19 configuration files, one per run definition",
     "Add new; never edit existing"],
], [4.4 * cm, 6.4 * cm, CONTENT_W - 10.8 * cm], small=True)

h3("C.2 Automated safeguards")
table([
    ["Safeguard", "Behaviour"],
    ["Fitting mask required", "Any baseline computation without an explicit mask raises an "
     "exception. Full coverage is permitted only in spatial hold-out mode"],
    ["Trading window assertion", "Feature extraction aborts if the derived stockout count "
     "fails to reproduce the source counter exactly"],
    ["Evaluation set hash", "An automated test fails if the file changes"],
    ["Dossier field guard", "Dossier generation raises if any derived label, stratum or "
     "deviation score appears in an annotation packet"],
    ["Build assertions", "Nine checks at evaluation-set construction; the build aborts if any "
     "fails"],
], [4.4 * cm, CONTENT_W - 4.4 * cm], small=True)

h3("C.3 Reproducibility record")
bullets([
    "Python 3.12 with all library versions pinned",
    "Random seed 42 for sampling; seeds 42, 43 and 44 for generative conditions",
    "Temperature zero; model version pinned and recorded in every result row",
    "Commit hash and configuration hash stamped into every result row",
    "Evaluation set frozen and hashed; verification is part of the test suite",
    "Thresholds pre-registered before any experiment",
    "Every figure generated by a named script from a named result file",
], SMALL)

h3("C.4 Documentation maintained alongside the code")
table([
    ["Document", "Purpose"],
    ["THESIS_FRAMEWORK", "Research position, questions, scope, expected outcomes"],
    ["CODING_GUIDE", "Module-level implementation specification"],
    ["DECISION_LOG", "Pre-registration record, D-001 to D-012, with rationale"],
    ["DATASET_JUSTIFICATION", "Full dataset assessment against the ten criteria"],
    ["GOLD_DATASET_PROCESS", "Construction and verification of the evaluation set"],
    ["EXPERIMENTAL_DESIGN", "Conditions, metrics, statistical plan"],
], [5.4 * cm, CONTENT_W - 5.4 * cm], small=True)

sp(14)
hr(0.9)
sp(8)
p("<b>Closing note.</b> No experimental result appears in this document, because no "
  "experiment has been run. Every figure reported is either a measurement taken "
  "directly from the data or a property of work already implemented. Anticipated "
  "outcomes are marked as such. The purpose of the pre-registration record in "
  "Section 14 is to ensure that when results do arrive, they can be shown not to "
  "have been obtained by adjusting the method until a favourable outcome appeared.",
  BODY)


# ============================================================ BUILD
class Doc(BaseDocTemplate):
    def afterPage(self):
        c = self.canv
        n = c.getPageNumber()
        if n == 1:
            return
        c.saveState()
        c.setStrokeColor(RULE)
        c.setLineWidth(0.4)
        c.line(LM, H - TM + 0.45 * cm, W - RM, H - TM + 0.45 * cm)
        c.setFont("Helvetica", 7.5)
        c.setFillColor(GREY)
        c.drawString(LM, H - TM + 0.62 * cm,
                     "Thesis Coding and Experimental Methodology Plan")
        c.drawRightString(W - RM, H - TM + 0.62 * cm, "25 September 2026")
        c.line(LM, BM - 0.35 * cm, W - RM, BM - 0.35 * cm)
        c.setFont("Times-Roman", 8.5)
        c.setFillColor(BLACK)
        c.drawCentredString(W / 2, BM - 0.78 * cm, str(n))
        c.restoreState()


OUT.parent.mkdir(parents=True, exist_ok=True)
doc = Doc(str(OUT), pagesize=A4, leftMargin=LM, rightMargin=RM,
          topMargin=TM, bottomMargin=BM,
          title="Thesis Coding and Experimental Methodology Plan",
          author="Candidate", subject="Methodology plan for supervisory review")
frame = Frame(LM, BM, CONTENT_W, H - TM - BM, id="body",
              leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate(id="std", frames=[frame])])
doc.build(F)

size = OUT.stat().st_size
print(f"written: {OUT}")
print(f"size   : {size/1024:.0f} KB")
