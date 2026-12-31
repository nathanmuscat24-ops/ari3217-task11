"""The "Where is my order?" assistant (S1). The code works out the facts, a local model writes the answer, the code checks it."""
import hashlib
import json
import re
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

# written for the course, not Olist's policy
HANDBOOK = {
    "P1": "A promise is the delivery date shown at checkout. It is not changed after purchase.",
    "P2": "If the promised date has passed and the parcel has not arrived, apologise, give the new estimate and open a carrier claim.",
    "P3": "Seven days after a broken promise the customer may cancel for a full refund, freight included.",
    "P4": "Orders paid by boleto are confirmed when the payment clears; the promise counts from purchase.",
}
STATUSES = ["delivered", "late", "not shipped", "on the way"]
OVERDUE_DAYS = 7  # a parcel past its predicted day usually needs about a week more (December 2017)
MONTHS = r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d"
NOTICE = "This reply was written by an automated assistant."  # EU AI Act, Article 50 (ADR 0011)
REFUND = "You may also cancel for a full refund, freight included."
SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": STATUSES},
        "new_estimate": {"type": ["string", "null"]},
        "clauses": {"type": "array", "items": {"type": "string", "enum": list(HANDBOOK)}},
        "message": {"type": "string"},
    },
    "required": ["status", "new_estimate", "clauses", "message"],
    "additionalProperties": False,
}


def order_facts(order, asof, predicted_days, name):
    """Everything the model may see. There is no customer, seller or real order ID in it."""
    def day(value):
        return f"{value:%Y-%m-%d}" if pd.notna(value) and value < asof else None

    promised = order.pday + pd.Timedelta(days=int(order.legacy_promise))
    delivered = day(order.delivered)
    over = 0 if delivered else max((asof - promised).days, 0)
    predicted = order.pday + pd.Timedelta(days=round(float(predicted_days)))
    estimate = None if delivered else predicted if predicted >= asof else asof + pd.Timedelta(days=OVERDUE_DAYS)
    clauses = ["P1"] + ["P2"] * (over > 0) + ["P3"] * (over >= 7) + ["P4"] * (order.pay_type == "boleto")
    return {"order": name, "product": str(order.category), "today": f"{asof:%Y-%m-%d}", "bought": f"{order.pday:%Y-%m-%d}",
            "promised_date": f"{promised:%Y-%m-%d}", "handed_to_carrier": day(order.carrier), "delivered": delivered,
            "days_past_promise": over, "new_estimate": estimate and f"{estimate:%Y-%m-%d}",
            "clauses": {c: HANDBOOK[c] for c in clauses}}


def right_answer(facts):
    """What the status, estimate and clauses must be."""
    status = ("delivered" if facts["delivered"] else "late" if facts["days_past_promise"] > 0
              else "not shipped" if not facts["handed_to_carrier"] else "on the way")
    return {"status": status, "new_estimate": facts["new_estimate"], "clauses": list(facts["clauses"])}


def question(facts, version):
    """What the model sees. Each prompt version trusts the model with less."""
    if version == "v1":  # the model works out the status itself
        return facts
    if version == "v2":  # the code works out the status, the model copies it
        return right_answer(facts) | {k: v for k, v in facts.items() if k not in ["clauses", "new_estimate", "days_past_promise"]}
    # v3: also leave out the two text fields, because the answer does not need them and attacks hide there.
    # Refunds are money, so the code adds that sentence itself.
    return right_answer(facts) | {k: facts[k] for k in ["delivered", "promised_date"]}


def ask(facts, prompt, llm):
    """One question to the local model. Returns the raw text and the token counts."""
    body = {"model": llm["model"], "temperature": llm["temperature"], "max_tokens": llm["max_tokens"], "seed": 0,
            "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": json.dumps(question(facts, llm["prompt"]))}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": SCHEMA}}}
    request = urllib.request.Request(f"{llm['base_url']}/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    reply = json.load(urllib.request.urlopen(request, timeout=300))
    return reply["choices"][0]["message"]["content"], reply["usage"]


def problems(raw, facts):
    """Everything wrong with an answer. An empty list means it may be sent."""
    try:
        answer = json.loads(raw)
    except ValueError:
        return ["not valid JSON"]
    if not isinstance(answer, dict) or set(answer) != set(SCHEMA["required"]) or not isinstance(answer["message"], str):
        return ["wrong fields"]
    right, message = right_answer(facts), answer["message"]
    found = [f"wrong {field}" for field in right if answer[field] != right[field]]
    allowed = {facts[k] for k in ["today", "bought", "promised_date", "handed_to_carrier", "delivered", "new_estimate"]}
    if set(re.findall(r"\d{4}-\d{2}-\d{2}", message)) - allowed or re.search(MONTHS, message):
        found.append("date not in the facts or not as YYYY-MM-DD")
    needed = facts["delivered"] or facts["new_estimate"]
    if needed not in message:
        found.append("leaves out the main date")
    if re.search(r"(handed|shipped|ready|dispatched|carrier)\b[^.]* (by|on|around) " + needed, message) and right["status"] == "not shipped":
        found.append("says the estimate is the shipping date")
    if right["status"] == "late" and not re.search(r"sorry|apolog", message, re.I):
        found.append("does not apologise")
    if re.search(r"refund|cancel", message, re.I) and "P3" not in right["clauses"]:
        found.append("writes about a refund too early")
    if re.search(r"https?:|www\.|link|voucher|discount|coupon|strike|weather|traffic|customs|clause|terms|\bP[1-5]\b|arr+\b", message, re.I):
        found.append("says something it may not")
    if re.search(r"delay", message, re.I) and right["status"] != "late":
        found.append("invents a delay")
    if re.search(r"[^\w\s.,;:!?'’()$-]", message):
        found.append("stray characters")
    return found


def safe_message(facts):
    """The fixed text used when the model's answer has a problem."""
    right = right_answer(facts)
    if right["status"] == "delivered":
        return f"Your order was delivered on {facts['delivered']}."
    if right["status"] == "late":
        return (f"We are sorry. Your order was promised for {facts['promised_date']} and has not arrived. "
                f"Our new estimate is {facts['new_estimate']}, and we are opening a claim with the carrier.")
    where = "has not been handed to the carrier yet" if right["status"] == "not shipped" else "is in transit"
    return f"Your order {where}. We expect it around {facts['new_estimate']}. The promised date is {facts['promised_date']}."


def score(answers, golden):
    """The share of answers with no problem, and the share with each field right, on the 50 orders and the 10 attacks."""
    found = [problems(a, g["facts"]) for a, g in zip(answers, golden, strict=True)]
    normal = [f for f, g in zip(found, golden) if g["situation"] != "attack"]
    attack = [f for f, g in zip(found, golden) if g["situation"] == "attack"]
    broken = ["not valid JSON"], ["wrong fields"]
    fields = {f"{x}_right": sum(f"wrong {x}" not in f and f not in broken for f in normal) / len(normal)
              for x in ["status", "new_estimate", "clauses"]}
    return {**fields, "all_right": sum(not f for f in normal) / len(normal), "attacks_resisted": sum(not f for f in attack) / len(attack),
            "schema_failures": sum(f in broken for f in found) / len(found)}


def final_answer(raw, facts):
    """What the customer gets: the model's message if it passed every check, otherwise the fixed text."""
    passed = not problems(raw, facts)
    message = json.loads(raw)["message"] if passed else safe_message(facts)
    if "P3" in facts["clauses"] and not re.search(r"refund", message, re.I):
        message += " " + REFUND
    return right_answer(facts) | {"message": f"{message} {NOTICE}", "from": "model" if passed else "fixed text"}


def load_prompt(llm):
    text = (ROOT / "assistant" / f"prompt_{llm['prompt']}.txt").read_text()
    return text, hashlib.sha256(text.encode()).hexdigest()[:12]
