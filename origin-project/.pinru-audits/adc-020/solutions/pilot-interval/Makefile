PYTHON ?= python3
.PHONY: check demo bench
check:
	$(PYTHON) -m compileall -q survival tests
	$(PYTHON) -m unittest discover -s tests -v
demo:
	$(PYTHON) -m survival data/demo.jsonl --workers 2 --checkpoint data/demo-checkpoint.json
bench:
	$(PYTHON) benchmarks/baseline.py
	$(PYTHON) benchmarks/interval.py
