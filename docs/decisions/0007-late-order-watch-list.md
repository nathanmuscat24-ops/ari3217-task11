# ADR 0007: Which late orders to warn customers about

Status: proposed, 30 Dec 2026. Customer service should confirm the capacity.

## Context

Customer service wants to warn people before a promise is broken. There is no new model: the list uses the given model's predicted day and the days already passed.

## The rule

An order joins the list when it has not arrived 5 full days after its predicted day, and its promised date has not passed. Each customer is contacted once. On a busy day, the orders closest to their promised date go first.

The 5 days were chosen on December 2017 as the shortest wait that fits 50 new orders a day. That capacity is an assumption: about one person's full day. The table shows February to June 2018 (`reports/watchlist.csv`).

| Contacts a day | Wait | Contacted orders that end up late | Late orders warned in time | Typical notice |
|---|---|---|---|---|
| 35 | 7.5 days | 82% | 87% | 1 day |
| **50** | **5 days** | **63%** | **98%** | **4 days** |
| 75 | 2 days | 40% | 100% | 7 days |

For comparison, 9.2% of all orders end up late.

## Decision

Plan for 50 a day. It warns almost every customer whose order will be late, about 4 days before the date. A typical day has 27 contacts, but about one day in three is full.

## What the customer is told

> Your order is taking longer than we expected. The date we gave you, [promised date], has not changed, but your parcel may arrive after it. If it has not arrived by then, we will send you a new estimate and open a claim with the carrier.

It does not blame the carrier or promise a new date, because the list cannot know either.

## Downside

- About 4 in 10 people contacted get their parcel on time after all, so the message says "may".
- A longer list means more unnecessary worry. A shorter one gives only a day's notice.
- The rule treats all regions the same. The North keeps today's date (ADR 0006), so its list should use that date instead.

## What would change this decision

A different capacity, or fewer than half of the contacted orders ending up late for a month.
