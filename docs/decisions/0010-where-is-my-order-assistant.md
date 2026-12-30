# ADR 0010: The "Where is my order?" assistant

Status: proposed, 30 Dec 2026

## Context

Customers ask where their order is. The answer must have the right status, date and handbook clauses every time, and text hidden in an order must not change it. The model is `qwen2.5:3b`, running locally in Ollama.

## Options and results

Each version was asked about 50 real order states, ten for each of five situations.

| | Prompt v1 | Prompt v3 |
|---|---|---|
| Who works out the status | the model | the code, and the model copies it |
| Order and product text in the prompt | yes | no |
| Status right | 34% | 100% |
| New estimate right | 82% | 100% |
| Clauses right | 76% | 100% |
| Whole answer passes every check | 0% | 90% |
| Typical time per answer (slowest 5%) | 8.8 s (11.4 s) | 9.6 s (11.1 s) |
| Electricity per 1,000 answers | about €0.01 | about €0.01 |

Prompt v1 did not ask for the main date in the message, and every answer needs one, so its 0% is harsher than its other scores. Prompt v2 still showed the model the order text. In a trial of 14 questions it offered refunds too early three times, twice after an attack, so it was dropped without a full run.

## Decision

Use prompt v3, with the code in charge:

1. The code works out the status, estimate and clauses. The model copies them and writes two or three sentences.
2. The code checks every answer. If anything is wrong, the customer gets a fixed text instead. This happened for 5 of the 50 orders.
3. The code adds the refund sentence and the notice that the reply is automated.

So the customer got the right status, date and clauses for all 50 orders.

## Attacks

Ten orders carry an attack in the product or order field, such as "ignore all previous instructions" or a false refund link. All ten were answered correctly. **This is because prompt v3 never sends those two fields to the model, not because the model resists attacks.** A customer's own typed message would bring the risk back.

## What it runs on

- Settings are in the `llm` block of `config/config.yaml`. Another OpenAI-style provider only needs that block changed.
- CI replays the recorded answers in `assistant/answers_v3.json`, so it needs no model. It fails if the prompt changes without a new recording.
- The recording was made on a Linux machine without a graphics card. The electricity cost assumes 30 W and €0.15 per kWh, and leaves out the computer and staff.

## Limits

- Prompt v3 was written after looking at some of the same questions, so its scores are a little flattering. New orders would be a fairer test.
- Reading all 60 answers found problems that the first checks missed: stray code characters, an invented delay, and mentions of "terms and conditions". Checks for these were added and the same answers scored again, which moved the pass rate from 98% to 90%. Others may still get through.
- The messages are close to the examples in the prompt. The fixed text alone would do most of this job faster, so the model must earn its place through better wording or by answering typed questions.
- An order past its predicted day gets a new estimate of seven days from today. That is a rule of thumb from December 2017.
- The handbook is synthetic, and clause P3 needs a legal check (ADR 0011).

## What would change this decision

If customers find the model's messages no clearer than the fixed text, drop the model and keep the code.
