PY ?= python
export PYTHONPATH := src

.PHONY: ci lint test validate gate train metrics splits drift kg export image

ci: lint test validate kg gate

lint:
	ruff check src scripts tests

test:
	$(PY) -m pytest -q tests

validate:
	$(PY) scripts/validate.py

kg:
	$(PY) scripts/kg.py verify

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

export:
	$(PY) scripts/export_model.py

image: export
	docker compose build
