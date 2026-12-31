# ADR 0009: Place knowledge at other training dates

Status: accepted, 30 Dec 2026. Adds evidence to ADR 0001.

## Context

ADR 0001 compared the model with and without place knowledge at one training date. One date could be luck, so this repeats it at three dates with three seeds each. Every run is scored on the same frozen holdout (`reports/knowledge_cuts.csv`).

| Training stops before | Days saved: order only | + states and regions | + all place context |
|---|---|---|---|
| 1 October 2017 | 1.65 | 1.69 | 1.79 |
| 1 November 2017 | 1.54 | 1.77 | 1.88 |
| 1 December 2017 | 2.13 | 2.59 | 2.50 |

States and regions saved more days in 9 of 9 runs, and all place context in 8 of 9. MAE also fell at every date.

## Decision

Keep the place features. The lookup table still supplies them, because it gives the same regions as the graph, so ADR 0001 does not change.

## Limits

- ADR 0001 used five seeds at the December date, and regions helped in only three of them. The first three seeds are the ones used here, so the December row looks better than the full picture.
- The gain at the October date is only 0.04 days.
- The three training sets overlap, so these are not nine independent tests.
