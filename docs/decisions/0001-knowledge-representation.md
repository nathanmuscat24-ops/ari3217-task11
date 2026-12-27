# ADR 0001: How to store the region knowledge

Status: accepted, 27 Dec 2026

## Context

Checkout could ask whether the seller and the customer are in the same region, as this could help give a more accurate delivery estimate.

## Options

1. A graph with rules (`kg/`). It makes it easier to represent and query multiple relationships. Version 1.0 has 18,564 facts, and it needs two more libraries and a build step.

2. A lookup table (`STATE_REGION` in `pipeline.py`). It already finds a seller's region without adding much complexity.

## Decision

The model uses the lookup table for now. For the current task, the graph adds complexity without giving the model information that the lookup table cannot already provide. The graph stays in the repo as a checked, versioned release.

## Evidence

Averages over five seeds on the frozen holdout (`reports/knowledge_runs.csv`):

| Inputs | MAE (days) | Days saved |
|---|---|---|
| Baseline | 5.73 | 2.16 |
| + states and regions | 5.62 | 2.42 |
| + coordinates | 5.46 | 2.40 |
| + route history | 5.60 | 2.48 |

Adding states and regions reduced MAE in all five runs, but only improved days saved in three. This shows that more accurate predictions do not always result in a better delivery promise for the customer. Since the graph and lookup table agreed on every order, I would keep using the simpler lookup table for now.

## Downside

The region information is stored in two places. If someone updates one without updating the other, the graph and model could use different regions for the same state. I added a consistency test that catches differences between the two mappings. However, it would not catch a factual mistake if both tables contained the same incorrect region.

## What the checks catch

The rules catch a state assigned to two regions and a missing state that is referenced by a seller. They do not catch a state in the wrong region: with Minas Gerais moved to the South, they found 0 violations, because the relationship was still structurally valid. Next, I would add a test that checks all 27 federal units against an authoritative mapping.

## If the region table changes

Rebuild the graph and any features that come from the table. If the model uses those features, retrain it and rerun the gate on the frozen holdout. If the change causes problems, restore the previous release and its model version, and check the fingerprint.

## What would change this decision

More complex questions that involve multiple relationships between sellers, locations and products.
