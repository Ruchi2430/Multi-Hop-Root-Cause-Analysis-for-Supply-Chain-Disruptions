# Multi-Hop Root Cause Analysis for Supply Chain Disruptions

**MSc research implementation | Retail stockout diagnosis | Knowledge Graphs + Generative AI**

## Project overview

Retail stockouts can arise from several related operational events: replenishment problems, unusually high demand, promotional activity, weather conditions, and recurring understocking. Predicting a root-cause *category* does not necessarily explain the sequence of events preceding a stockout.

This project implements and evaluates a **graph-supported Generative AI framework** that retrieves possible multi-hop event paths and asks an LLM to select an evidence-supported explanation using the individual retail case. The purpose is to investigate **possible** causes, not to claim that statistical associations prove real-world causation.

## Research objectives

1. Detect abnormal retail stockouts and prepare comparable reference cases.
2. Represent permitted operational event relationships in a weighted knowledge graph.
3. Retrieve candidate root-cause paths through backward multi-hop graph search.
4. Compare graph-only, statistical, vector-retrieval, LLM-only, and graph-supported LLM methods.
5. Evaluate classification accuracy, explanation-chain quality, grounding, confidence, and selected component ablations.

## Dataset

**Source:** [FreshRetailNet-50K (Dingdong-Inc)](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K)

The research uses approximately **4.5 million training records** with product/store identifiers, hourly sales and stock status, promotions, calendar information, and weather observations. A stockout is marked abnormal if it lasts **at least 3 trading hours** and exceeds the historical **90th percentile** for the corresponding store-product series.

The original dataset is **not included** in this repository because of its size. Download the training Parquet file from the dataset source and place it at:

```text
datasets/train.parquet
```

Some generated files in `data/processed/`, large prediction outputs, and embedding caches may also be omitted. Scripts that regenerate artifacts require the original dataset and their upstream outputs. **The repository is not necessarily ready for an end-to-end run immediately after cloning.**

## Architecture

```text
FreshRetailNet (datasets/train.parquet)
       |
       v
Data extraction and feature engineering
       |
       v
Abnormal-stockout detection and reference labeling
       |
       +--> Gold evaluation cases (200)
       +--> Historical retrieval pool (20,001)
       +--> Graph-estimation corpus (40,000: 20,000 disruptions + 20,000 controls)
                                                        |
                                                        v
                                             Weighted causal-event graph
                                              (JSON; 13 retained edges)
                                                        |
                    Individual stockout case -----------+
                                                        v
                                              Activate relevant nodes
                                                        |
                                                        v
                                             Backward graph traversal
                                                (up to 5 hops)
                                                        |
                                              Candidate explanation paths
                                                        |
                                                        v
                                      GPT-OSS-20B via Groq API (EXP-06)
                                                        |
                                                        v
                                         Structured diagnosis and cited edges
                                                        |
                                                        v
                                            Evaluation and research reports
```

**Important:** The graph is stored in `data/processed/causal_graph.json` and searched using Python. Although a Neo4j driver is listed among dependencies, a running Neo4j server is **not required** for this completed graph-traversal implementation.

## Technology stack

| Component | Technologies |
|---|---|
| Programming and data processing | Python 3.12, Pandas, NumPy, PyArrow |
| Statistical analysis | SciPy, Statsmodels, Scikit-learn |
| Graph construction and traversal | Python, ontology YAML, weighted JSON event graph; NetworkX dependency |
| Vector-RAG baseline | Sentence Transformers (`all-MiniLM-L6-v2`) |
| LLM inference | Groq API, `openai/gpt-oss-20b` |
| Configuration and testing | YAML, Pytest |
| Outputs | Parquet, JSON, tables and figures |

The language model is **called via API; it is not trained or fine-tuned** in this project. This implementation does **not** use Azure OpenAI or AWS QuickSight.

## Repository structure

```text
config/           Frozen thresholds, ontology, model and experiment YAML files
src/
  labeling/       Gold evaluation set and historical retrieval pool
  graph/          Graph corpus, activation, statistical relationships
  retrieval/      Backward multi-hop graph traversal
  reasoning/      Prompt construction, Groq client, grounding checks
  runner/         Experiment pipelines, execution, resume and scoring
  evaluation/     Classification, path and comparison metrics
  reporting/      Research tables and figures
data/             Processed datasets and graph artifacts (some may be omitted)
datasets/         Original dataset (download separately; may be absent on GitHub)
results/          Predictions, metrics, tables and figures (partial uploads possible)
tests/            Automated checks
docs/             Research framework, decisions and implementation documentation
requirements.txt Python dependencies
Makefile          Selected local tasks
pytest.ini        Pytest settings
```

## Installation (Windows PowerShell)

```powershell
git clone https://github.com/Ruchi2430/Multi-Hop-Root-Cause-Analysis-for-Supply-Chain-Disruptions.git
cd Multi-Hop-Root-Cause-Analysis-for-Supply-Chain-Disruptions
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

For LLM-based experiments, create a local `.env` file containing your **own** API credential or configure the environment variable directly:

```dotenv
GROQ_API_KEY=your_own_key_here
```

Never commit `.env` or API keys to GitHub. The statistical and graph-only methods do not require an LLM API key.

## Rebuilding research artifacts

Run from the repository root after downloading `datasets/train.parquet`. The scripts have upstream dependencies and should be run in order:

```powershell
python -m src.labeling.build_gold_200
python -m src.labeling.build_retrieval_pool
python -m src.graph.corpus
python -m src.graph.build
```

Expected artifacts include `data/processed/gold_200.parquet`, `retrieval_pool.parquet`, `graph_corpus.parquet`, and `causal_graph.json`.

The reference dataset was frozen for the reported experiments; **rebuilding or modifying it can produce a different file hash**. The original README records the expected first 16 hexadecimal characters of the gold-data SHA-256 as `bfeb38a57954b3db`. The runner checks this integrity constraint, so do not casually change the reference labels, thresholds or selection rules and present new outputs as reproductions of the published scores.

## Running experiments

Examples of supported runner commands:

```powershell
# Simple majority baseline
python -m src.runner.run --exp exp_00

# Graph-only baseline
python -m src.runner.run --exp exp_05

# Proposed Graph + GenAI model (requires GROQ_API_KEY)
python -m src.runner.run --exp exp_06 --seed 42

# Run tests
python -m pytest tests/ -q
```

Configuration files are in `config/experiments/`; additional `run_sharded.py`, `resume.py`, and `score.py` scripts support long-running API experiments and score saved predictions. The presence of an experiment YAML file does not imply that its evaluation was completed.

## Experimental methods

| Experiment | Approach |
|---|---|
| EXP-00 | Majority-class prediction |
| EXP-01 | Unstructured LLM using case evidence |
| EXP-02 | Vector retrieval of similar historical cases + LLM |
| EXP-03 | Statistical conditional-lift baseline |
| EXP-04 | Rule-recovery diagnostic (not an independent competitive baseline) |
| EXP-05 | Graph-only highest-scoring path |
| EXP-06 | **Proposed** graph retrieval + case-specific GenAI explanation |

Five completed ablations investigated **1-, 2-, and 3-hop** retrieval (`ABL-01`–`ABL-03`), **uniform graph-edge weights** (`ABL-06`), and **removing abstention** (`ABL-07`).

## Key research results

*Main development evaluation: 100 Task A root-cause cases; 64 Task B explanation-chain cases. LLM figures average three seeds (42, 43, 44). Values measure agreement with rule-derived reference labels/chains.*

| Experiment | Accuracy@1 | Accuracy@3 | Macro F1 | Path F1 |
|---|---:|---:|---:|---:|
| EXP-00 — Majority | 20.00% | 47.00% | 0.056 | N/A |
| EXP-01 — LLM | 57.67% | 88.67% | 0.556 | 0.632 |
| EXP-02 — Vector RAG | 75.67% | 97.33% | 0.754 | 0.770 |
| EXP-03 — Statistical | **91.00%** | **100.00%** | **0.906** | 0.640 |
| EXP-05 — Graph only | 65.00% | 91.00% | 0.662 | 0.748 |
| EXP-06 — Graph + GenAI | 79.00% | 93.00% | 0.793 | **0.819** |

**Interpretation:** The statistical baseline had the highest competitive **classification** accuracy. The proposed Graph + GenAI system achieved the highest mean **Path F1** and improved classification accuracy over graph-only retrieval by **14 percentage points** (65% to 79%). Vector RAG achieved the highest **exact chain match** (52.08%). The proposed system's Path F1 advantage over Vector RAG and graph-only retrieval was **not** statistically established in the reported post-hoc comparisons.

In the additional 100-case holdout evaluation (one seed), EXP-02 and EXP-06 each achieved **76%** root-cause accuracy; EXP-06 achieved **0.867** Path F1. This holdout came from the same dataset and is not cross-retailer validation.

## Reliability and limitations

- The reference root causes and most expected event chains were **rule-derived**, not independently validated by retail experts.
- Graph edges reflect statistical associations plus permitted domain structure; they do **not** establish true causation.
- The reported `1.000` event grounding score checks **valid event vocabulary**, not the truth of every narrative statement.
- Some historical features may use later observations; a fully prospective, time-isolated evaluation was not completed.
- The study uses one retail dataset and does not establish operational improvements, financial savings or universal generalization.
- The system can return `insufficient_evidence` when no acceptable graph path exists; forcing fallback answers can trade evidence discipline for greater coverage.

## Future work

Expert-annotated root causes, prospective time-ordered testing, additional retailers, richer supplier/replenishment data, stronger evidence verification, and controlled evaluation with retail analysts.

## Reference and attribution

- Dataset: [Dingdong-Inc / FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K)
- Research findings: accompanying MSc dissertation methodology, implementation, results and conclusion chapters.

> **Research prototype:** Do not treat automatically generated diagnoses as confirmed causes or use them as the sole basis for operational decisions.
