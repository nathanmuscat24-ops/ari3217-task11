# ADR 0006: One buffer for Brazil, but not for the North yet

Status: proposed, 30 Dec 2026. Limits ADR 0004. Needs the board's sign-off.

## Context

One buffer for the whole country can hide regions that get longer or later promises. The table shows the frozen holdout, February to June 2018 (`reports/fairness.csv`, which also has 95% ranges).

| Customer region | Orders | Median delivery | Legacy: days, late | +9 days: days, late |
|---|---|---|---|---|
| Southeast | 23,435 | 9 days | 22.9, 9.2% | 21.4, 7.9% |
| South | 4,682 | 13 days | 27.7, 9.0% | 25.6, 8.4% |
| Center-West | 2,004 | 14 days | 27.1, 11.4% | 26.9, 8.4% |
| Northeast | 3,020 | 20 days | 30.3, 21.5% | 30.8, 17.4% |
| North | 546 | 24 days | 39.1, 20.1% | 32.5, **25.5%** |

## What this shows

- Four regions get fewer late orders. The Northeast gets a promise about half a day longer, and the others get a shorter one.
- The North gets a promise 6.6 days shorter, but it is broken more often: 25.5% against 20.1%. December showed the same problem before the holdout: 21.4% late against 5.1%, on 98 orders. Every region was later than the legacy date in that slow month, but the North by far the most.
- Today's date is not fair either. Customers in the Northeast and North already get about twice as many late orders as the Southeast.

## Options

1. One national buffer everywhere. Simple, but it makes the North worse.
2. One buffer per region, by the same cost rule. The North drops to 18.1% late, but its buffer rests on 98 December orders. The Southeast becomes slightly later than today, 9.3% against 9.2%.
3. One national buffer, with the North staying on today's date until there is more data.

## Decision

Propose option 3. No region gets more late orders than today. Across Brazil the promise is 23.5 days with 9.1% late. Checkout calls the service only for customers outside the North, and monitoring reports the late rate for each region.

## Is one national tolerance fair?

Not on its own. A national average of 9.2% hides 7.9% in the Southeast and 25.5% in the North. Forcing the same late rate everywhere would need much longer promises in the North and Northeast, where parcels travel furthest. The fairer first step is that nobody is worse off, and that customers in slow regions are told the truth about the wait.

## Downside

- The North stays on a date that is late for one customer in five.
- 546 orders are few. The 95% range for the North at +9 days is 21.7% to 28.8%.
- Region is only a rough guide to who the customers are. The data has no income or rural and urban information.

## What would change this decision

At least 500 matured orders from the North in the months used to choose the buffer, giving a buffer that is no later than today's date.
