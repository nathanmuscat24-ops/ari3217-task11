PY ?= python
export PYTHONPATH := src

.PHONY: ci lint test validate gate train metrics splits drift

ci: lint test validate gate

lint:
	ruff check src scripts tests

test:
	$(PY) -m pytest -q tests

validate:
	$(PY) scripts/validate.py

gate:
	$(PY) scripts/gate.py

train:
	$(PY) scripts/train.py --name $(NAME) $(ARGS)

metrics:
	$(PY) scripts/metrics_compare.py

splits:
	$(PY) scripts/split_compare.py

drift:
	$(PY) scripts/drift.py
