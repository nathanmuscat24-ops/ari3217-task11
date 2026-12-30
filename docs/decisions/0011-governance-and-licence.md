# ADR 0011: Licence, privacy, the EU AI Act and consumer law

Status: proposed, 30 Dec 2026. This is a student's reading of the sources, not legal advice. The last section lists the questions for counsel.

## Licence

| What | Terms | What it means here |
|---|---|---|
| Olist dataset | CC BY-NC-SA 4.0 [1] | Credit Olist, no commercial use, and share anything adapted from the data under the same licence |
| Qwen2.5 3B, the assistant's model | Qwen Research License [2] | Fine for coursework. A company would need another model, such as Qwen2.5 1.5B or 7B, which are Apache 2.0 |

**Decision:** this project stays a teaching project. A real shop must retrain on its own orders. The raw data is not committed. The 50 test orders in `assistant/golden.json` and the tables in `reports/` come from the dataset, so they are shared under CC BY-NC-SA 4.0 with credit to Olist.

## Can a customer be identified again?

The dataset has no names, but a few ordinary details are enough to single out an order. This was measured on the project's orders, January 2017 to June 2018:

| What someone already knows | Orders that are the only match |
|---|---|
| State and purchase date | 3.2% |
| + product category | 40.4% |
| + price | 94.2% |

A neighbour or a colleague could know all four. So hashing the customer ID is not anonymisation, and the data should be treated as personal data.

**Decision:**

- Review text and customer IDs are never stored in the repository.
- The assistant's model sees only dates, a status and clause names. It does not see the customer, state, price or product.
- The golden set has no Olist IDs, state or price. It still has real dates and categories, so an order in it could be matched to the public dataset. This is accepted because that dataset is already public. It would not be acceptable with a shop's own orders.
- The service logs each promise. A real shop needs a deletion date for that log.

## EU AI Act

The Digital Omnibus, Regulation (EU) 2026/1744, changed several dates in 2026 [3].

| | Promise service | Chatbot |
|---|---|---|
| Is it an AI system? | Probably, because it learns from data | Yes |
| High risk? | Not on our reading. Delivery dates are not one of the Annex III uses, such as hiring, credit or education. Those rules now start on 2 December 2027 | Not on our reading, for the same reason |
| Transparency (Article 50) | It does not talk to people, so the chatbot duty does not apply | Customers must be told that they are dealing with an AI system unless it is obvious. In force since 2 August 2026 [4] |
| AI literacy (Article 4) | The company must support staff in learning how it works [4] | The same |

**Decision:** every chatbot reply ends with "This reply was written by an automated assistant." The code adds it, so the model cannot leave it out.

## Consumer law

- **EU:** the trader must deliver by the agreed time, or within 30 days if none was agreed. After a missed date the customer normally gives a reasonable extra period and can then cancel for a full refund. If the date was essential, they can cancel at once (Directive 2011/83/EU, Article 18 [5]). So the date at checkout is probably a commitment, not only an estimate.
- **Brazil:** a missed delivery date is treated as breaking the offer under Article 35 of the Consumer Code. The customer can insist on delivery, take an equivalent product, or cancel and get everything back, freight included [6].
- **A conflict in the course handbook:** clause P3 allows a refund only seven days after the broken promise. Article 35 does not mention such a wait. The handbook is synthetic, so the assistant follows it here, but a real shop should not use P3 before counsel has checked it.
- **What this means for the buffer:** at +9 days, 9.2% of promises are broken. Each one may give a customer the right to cancel, which the R$30 cost of a late order may not cover.

## Questions for counsel

1. Is the checkout date a binding delivery date, and does calling it an "estimate" change that?
2. Is clause P3 lawful in Brazil and in the EU?
3. Are models trained on this dataset "adapted material" under its licence?
4. What is the legal basis under the GDPR and Brazil's LGPD for logging promises, and how long may the log be kept?
5. Does giving regions different promises raise a discrimination issue?

## What would change this decision

Real customer data, a launch in the EU or Brazil, or using the predictions for refunds, sellers or staff.

## Sources

1. [CC BY-NC-SA 4.0 legal code](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode)
2. [Qwen2.5 release notes, model licences](https://qwenlm.github.io/blog/qwen2.5-llm)
3. [Osabee, Digital Omnibus on AI: what changed](https://www.osabee.com/wake/guides/digital-omnibus-ai-act-what-changes/)
4. [Goodwin, EU AI Act transparency obligations in force, August 2026](https://www.goodwinlaw.com/en/insights/publications/2026/08/alerts-technology-dpc-eu-ai-act-transparency-obligations-now-in-force)
5. [Directive 2011/83/EU, Article 18](https://www.legislation.gov.uk/eudr/2011/83/article/18)
6. [Jus.com.br, Atrasos na entrega de produtos](https://jus.com.br/artigos/84338/atrasos-na-entrega-de-produtos)

Sources 3, 4 and 6 are summaries by third parties, not the law itself.
