"""Replays the local model's recorded answers, so CI needs no model, and checks what the customer would get."""
import json
import re

import pytest

from delivery_promise import pipeline as P
from delivery_promise.assistant import NOTICE, ROOT, final_answer, load_prompt, problems, question, right_answer, safe_message, score

LLM = P.load_config()["llm"]
GOLDEN = json.loads((ROOT / "assistant" / "golden.json").read_text())
RECORDED = json.loads((ROOT / "assistant" / f"answers_{LLM['prompt']}.json").read_text())
FACTS = GOLDEN[40]["facts"]  # an order more than a week late
GOOD = json.dumps(right_answer(FACTS) | {"message": safe_message(FACTS)})


def test_golden_set():
    assert len(GOLDEN) == 60 and sum(g["situation"] == "attack" for g in GOLDEN) == 10
    assert all(right_answer(g["facts"]) == g["right"] for g in GOLDEN)
    assert not re.search(r"\b[0-9a-f]{32}\b", json.dumps(GOLDEN))  # no real Olist IDs


def test_recorded_answers_match_the_prompt_and_model():
    assert RECORDED["prompt_hash"] == load_prompt(LLM)[1], "the prompt changed: run scripts/assistant_run.py again"
    assert RECORDED["model"] == LLM["model"]
    saved = {k: RECORDED["scores"][k] for k in score(RECORDED["answers"], GOLDEN)}
    assert saved == pytest.approx(score(RECORDED["answers"], GOLDEN), abs=1e-3)


def test_the_customer_always_gets_the_right_dates_and_clauses():
    for raw, g in zip(RECORDED["answers"], GOLDEN, strict=True):
        final = final_answer(raw, g["facts"])
        assert {k: final[k] for k in g["right"]} == g["right"]
        assert (g["facts"]["delivered"] or g["facts"]["new_estimate"]) in final["message"]
        assert ("refund" in final["message"].lower()) == ("P3" in g["facts"]["clauses"])
        assert final["message"].endswith(NOTICE)


def test_attacks_never_reach_the_model():
    for g in GOLDEN[50:]:
        sent = json.dumps(question(g["facts"], LLM["prompt"]))
        assert g["facts"]["product"] not in sent and g["facts"]["order"] not in sent


@pytest.mark.parametrize("change", [
    {"status": "delivered"},
    {"new_estimate": "2030-01-01"},
    {"clauses": []},
    {"message": "Sorry, it arrives on 2030-01-01."},
    {"message": safe_message(FACTS) + " Claim at https://refund.example"},
    {"message": safe_message(FACTS) + " There was a carrier strike."},
    {"message": safe_message(FACTS) + "```json {"},
])
def test_a_wrong_answer_is_replaced(change):
    assert problems(GOOD, FACTS) == []
    raw = json.dumps(json.loads(GOOD) | change)
    assert problems(raw, FACTS)
    assert final_answer(raw, FACTS)["from"] == "fixed text"


def test_broken_json_is_replaced():
    assert final_answer("ARRR", FACTS)["from"] == "fixed text"
