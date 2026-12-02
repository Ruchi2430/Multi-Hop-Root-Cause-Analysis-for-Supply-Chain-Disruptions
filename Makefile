.PHONY: setup gold test lint clean tree

setup:
	python -m venv .venv && .venv/Scripts/pip install -r requirements.txt

gold:                      ## rebuild the 200-case evaluation set
	python -m src.labeling.build_gold_200

verify:                    ## confirm the gold set has not changed
	python -c "import hashlib,pathlib;h=hashlib.sha256(pathlib.Path('data/processed/gold_200.parquet').read_bytes()).hexdigest()[:16];print(h);assert h=='bfeb38a57954b3db','GOLD SET CHANGED'"

test:
	pytest tests/ -q

tree:
	python -c "import pathlib;[print(p) for p in sorted(pathlib.Path('src').rglob('*.py'))]"

clean:
	rm -rf results/raw/* logs/* && find . -name __pycache__ -type d -exec rm -rf {} +

# --- targets below become active as modules are implemented ---
# graph:   python -m src.graph.build
# eval:    python -m src.runner.run --tier 1
