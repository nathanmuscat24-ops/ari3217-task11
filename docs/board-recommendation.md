# Can we promise faster delivery?

For the board, 30 December 2026

**Yes. We recommend a promise about one day shorter on average, with fewer late orders. Two regions differ: the North stays on today's date, and the Northeast gets a slightly longer promise.**

| February to June 2018, 33,687 orders | Average promise | Late or never delivered |
|---|---|---|
| Olist's date today | 24.7 days | 10.6% |
| **Recommended: new promise, North stays on today's date** | **23.5 days** | **9.1%** |
| Cautious option: at most 8% late | 28.8 days | 5.6% |

## Why this option

- The model predicts the typical delivery day for each order, and we add 9 days for safety. Nine days had the lowest total cost when we tested it on December 2017.
- The cautious option breaks fewer promises, but it is 4 days longer than today's. You asked for a shorter one.
- At the same share of late orders as today, the model could promise 2.4 days less (95% range 2.3 to 2.9). We suggest using part of that gain to be late less often.

## What it assumes

- A late order costs R$30, and each day of promise costs R$0.50 per order. Nobody has measured these. If a late order really costs R$60, the cautious option is the better one.
- The network performs as it did in 2018. In a slow month more promises will break: 16.6% were late in March at this setting, and 2.6% in June.

## Who could lose

Customers in the North. The new promise would be 6.6 days shorter there, but 25.5% would be late, against 20.1% today. They keep today's date until we have more of their orders.

Customers in the Northeast would see a promise about half a day longer, 30.8 days instead of 30.3. In return, fewer of their orders would be late: 17.4% instead of 21.5%.

## How we keep it safe

- We check the late rate every week. Two weeks in a row above 8% triggers a review, and above today's level we go back to the old date.
- When an order runs late, we warn the customer. In our test, the list caught 98% of late orders, usually 4 days ahead, at up to 50 contacts a day. That test used the 9-day promise in every region, including the North.

## What we need from you

1. Approve the 9 extra days, and the North staying on today's date.
2. Ask finance and customer service to measure the two costs above.
3. Ask counsel whether the date at checkout is legally binding, before launch.

This study uses Olist's public data, which is licensed for non-commercial use. A real launch needs the model retrained on our own orders.

*Evidence: `docs/decisions/0004`, `0006`, `0007` and `0011`; `reports/buffer_cost.csv` and `reports/fairness.csv`.*
