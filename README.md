# Multi-Hop Root Cause Analysis for Supply Chain Disruptions

MSc thesis implementation. Traces the chain of causes behind retail stockouts
and explains it in business language, with every claim cited to graph evidence.

## Status

| Stage | State |
|---|---|
| Design & pre-registration | Complete - `docs/DECISION_LOG.md` D-001..D-011 |
| Gold evaluation set | Built - 200 cases, `SHA256[:16] = bfeb38a57954b3db` |
| Pipeline | In progress |

## Quick start

```bash
python -m venv .venv && .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env          # add your API key
docker run -d --name neo4j -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/thesis2026 neo4j:5
make gold                     # rebuild the 200-case evaluation set
```

## Documentation

| Read this | For |
|---|---|
| `docs/THESIS_FRAMEWORK.md` | What the thesis claims |
| `docs/CODING_GUIDE.md` | How to build it |
| `docs/DECISION_LOG.md` | What is frozen and why |
| `docs/GOLD_DATASET_PROCESS.md` | How the evaluation set was made |
| `docs/EXPERIMENTAL_DESIGN.md` | The 18 experiments |

## Critical rules

1. `config/thresholds.yaml` is **frozen**. Changing it invalidates every result.
2. Baselines require an explicit `fit_mask`. There is no full-input default.
3. Derived labels are **never** tuned to match human annotations.
4. The gold set is frozen; verify its hash before every run.
