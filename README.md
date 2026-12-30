# Task 11, delivery promise (ARI3217)

Packaging, gating, tracking and monitoring of the course's given checkout-time delivery model (Olist, Task 11).
The model is the notebook's own code, unchanged (`src/delivery_promise/pipeline.py`).

- **Data**: Kaggle `olistbr/brazilian-ecommerce` (Olist, CC BY-NC-SA 4.0, teaching use only). Not committed. Put the nine CSVs in `data/raw/olist/` or point `OLIST_DIR` at them.
- **Window**: purchases Jan 2017 to Jun 2018 (later months are truncated in the extract).
- **Cut**: the model is trained on 1 Feb 2018 with labels as known that day. An order still undelivered at the cut keeps its age as a lower bound (censoring rule).
- **Frozen holdout**: purchases 1 Feb to 30 Jun 2018, 33,687 orders, SHA-256 in `config/config.yaml`.

```
pip install -r requirements.txt
make ci                                  # lint, tests, data validation, gate (in that order)
make train NAME=baseline ARGS=--register # MLflow run, registered as delivery-promise
python scripts/registry.py show
```

## Promise service

```
make image                        # train the model and build the container
docker compose up -d --wait       # the service on localhost:8080, with Postgres
python scripts/replay.py          # 200 orders must get the same promise as the pipeline
docker compose down
```

`POST /promise` takes the checkout features and returns the date with the model and buffer versions. The buffer is chosen by cost (ADR 0004).

Decisions are in `docs/decisions/`. The model card is `MODEL_CARD.md`.
