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

## Project checks

```
python scripts/reproduce.py        # C2: the notebook's numbers, with tolerances
python scripts/buffer_cost.py      # C3: buffer by cost against a late-rate tolerance
python scripts/weekly_late.py      # C5: the weekly late rate and its alert
python scripts/knowledge_cuts.py   # E1: place knowledge at three training dates (about 2 minutes)
python scripts/fairness.py         # E2: promise and late rate by region
python scripts/watchlist.py        # E4: which late orders to warn customers about
```

## "Where is my order?" assistant

It runs on a local model (`qwen2.5:3b` in Ollama). CI replays the recorded answers, so it needs no model.

```
python scripts/assistant_rescore.py   # the scores of the recorded answers
ollama pull qwen2.5:3b                # only for a new recording
python scripts/assistant_run.py       # asks all 60 questions and logs the run to MLflow
```

Decisions are in `docs/decisions/`, the model card is `MODEL_CARD.md`, and the one-page summary is `docs/board-recommendation.md`.

The orders in `assistant/golden.json` and the tables in `reports/` are adapted from the *Brazilian E-Commerce Public Dataset by Olist* and shared under CC BY-NC-SA 4.0 (ADR 0011).
