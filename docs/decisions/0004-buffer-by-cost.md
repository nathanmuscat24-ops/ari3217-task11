# ADR 0004: Choose the buffer by cost

Status: proposed, 30 Dec 2026. It needs the board's sign-off before checkout uses it.

## Context

The model predicts the median delivery day, and a buffer of extra days turns it into a promise. So far the buffer was the smallest one that kept December 2017 at or under 8% late. That gave +14.5 days and a promise 4.1 days longer than today's, while the board asked for a shorter one.

## Options

Both buffers were chosen on December 2017 and then checked on the frozen holdout, February to June 2018 (`reports/buffer_cost.csv`).

| | Buffer | Mean promise | Late or never delivered | Expected 1-star |
|---|---|---|---|---|
| Legacy date (today) | none | 24.7 days | 10.6% | 11.5% |
| 8% late tolerance | +14.5 days | 28.8 days | 5.6% | 9.0% |
| Lowest cost | +9 days | 23.4 days | 9.2% | 10.7% |

The cost rule adds R$30 for each late order and R$0.50 for each day of promise, per order, and picks the buffer with the lowest total.

## Decision

Propose the cost rule, +9 days. It is shorter than today's promise and has fewer late orders. At the assumed prices it is worth about R$1,115 per 1,000 orders against today. The 8% rule loses about R$561.

## How much this depends on the prices

- Only the ratio of the two prices matters. R$30 and R$0.50 is a ratio of 60.
- At R$60 per late order the cost rule also picks +14.5 days. So the 8% tolerance fits a business that thinks a late order costs about twice as much as we assumed.
- If a day is worth too much compared with a late order, there is no sensible buffer. Those rows are empty in the report.
- Both prices are assumptions from the course notebook. They were not measured.

## What the 1-star figure assumes

It uses the share of 1-star reviews at each distance from the promised date, learned on orders bought before December 2017. It assumes customers judge the date they were shown in the same way when a different date is shown, and that only the delivery date matters. It runs a little low: it expects 11.5% for the legacy date, and 12.3% was observed.

## Downside

- December allowed 14.2% late at this buffer. The holdout was better only because spring 2018 was faster.
- February was 15.0% late, the same as the legacy date, and March 16.6% against 20.8%. June was slightly worse than the legacy date, 2.6% against 1.9%.
- It breaks the 8% ceiling in ADR 0002, so the gate has to change before this buffer can ship.

## Sign-off

The board owns the late-rate tolerance and the buffer. Finance should confirm the value of a shorter promise, and customer service the cost of a late order. The project lead owns the model and the gate.

## What would change this decision

A measured late-order cost near R$60 or above, or two weeks in a row above the legacy date's late rate.
