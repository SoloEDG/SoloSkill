PYTHON ?= python3
.PHONY: check demo bench
check:
	$(PYTHON) -m unittest discover -s tests -v
	$(PYTHON) -m compileall -q pt
demo:
	$(PYTHON) -m pt.cli
bench:
	$(PYTHON) tools/benchmark.py
