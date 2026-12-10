"""Toy-example tests for parsing and every metric, run before the real experiment:  pytest -q"""
import json
import pytest
from common import KEYS, loc_f1, normalise
from metrics import accuracy, confusion, macro_f1, score_run, slot_prf
from parse import parse

GOLD = {"claim_type": "third_party_liability", "urgency": "high", "policy_number": "MOT-2291847",
        "incident_date": "2026-10-21", "location": "Andheri flyover", "vehicle_reg_no": "MH02AB1234",
        "estimated_amount_inr": 45000, "injury_reported": True, "police_report_filed": None}


def test_accuracy_and_macro_f1_by_hand():
    gold, pred = ["a", "a", "b", "c"], ["a", "b", "b", "c"]
    assert accuracy(gold, pred) == 0.75
    # a: tp1 fp0 fn1 -> 2/3 ; b: tp1 fp1 fn0 -> 2/3 ; c: 1  => (2/3 + 2/3 + 1) / 3
    assert macro_f1(gold, pred, ["a", "b", "c"]) == pytest.approx((2 / 3 + 2 / 3 + 1) / 3)


def test_macro_f1_ignores_classes_absent_from_gold_and_punishes_invalid():
    assert macro_f1(["a", "a"], ["a", "INVALID"], ["a", "b"]) == pytest.approx(2 / 3)


def test_confusion_counts_invalid_column():
    m = confusion(["a", "b", "b"], ["a", "a", "zzz"], ["a", "b"])
    assert m["a"]["a"] == 1 and m["b"]["a"] == 1 and m["b"]["INVALID"] == 1


def test_slot_prf_wrong_value_is_fp_and_fn():
    items = [("x", "x", True), ("y", "x", False), (None, "x", False), ("z", None, False), (None, None, True)]
    p, r, f1 = slot_prf(items)            # tp=1, fp=2, fn=2
    assert (p, r) == (pytest.approx(1 / 3), pytest.approx(1 / 3)) and f1 == pytest.approx(1 / 3)


def test_normalise_values():
    n = normalise({"policy_number": "mot 2291847", "vehicle_reg_no": "mh 02 ab-1234", "estimated_amount_inr": "45,000",
                   "injury_reported": "true", "incident_date": "2026-10-21", "claim_type": " Theft ", "urgency": "LOW"})
    assert n["policy_number"] == "MOT-2291847" and n["vehicle_reg_no"] == "MH02AB1234"
    assert n["estimated_amount_inr"] == 45000 and n["injury_reported"] is True
    assert n["claim_type"] == "theft" and n["urgency"] == "low"
    assert normalise({"incident_date": "21 Oct"})["incident_date"].startswith("INVALID")


def test_location_matching():
    assert loc_f1("near Andheri flyover", "Andheri flyover") == 1.0
    assert loc_f1("outside home in Sion", "Sion") >= 0.5
    assert loc_f1("Hadapsar", "GST Road, Chengalpattu") == 0.0


def test_parse_plain_json_and_fenced_json():
    good = json.dumps(GOLD)
    r = parse(good)
    assert r["json_ok"] and r["schema_ok"] and r["format_ok"] and r["pred"]["policy_number"] == "MOT-2291847"
    r = parse("```json\n" + good + "\n```")
    assert r["json_ok"] and r["schema_ok"]


def test_parse_cot_strips_reasoning():
    text = "<reasoning>bike rider hurt {not json} so TP</reasoning>\n<answer>" + json.dumps(GOLD) + "</answer>"
    r = parse(text, cot=True)
    assert r["format_ok"] and r["schema_ok"] and r["reasoning"].startswith("bike rider")
    r = parse("thinking... " + json.dumps(GOLD), cot=True)     # no tags: falls back, but format_ok is False
    assert r["json_ok"] and not r["format_ok"]


def test_parse_failures():
    assert not parse("Sorry, I cannot help with that.")["json_ok"]
    bad = dict(GOLD, claim_type="windshield", estimated_amount_inr="45k")
    r = parse(json.dumps(bad))
    assert r["json_ok"] and not r["schema_ok"]
    r = parse(json.dumps({k: GOLD[k] for k in KEYS[:3]}))
    assert not r["schema_ok"] and any("missing keys" in p for p in r["problems"])


def test_score_run_on_two_toy_messages():
    recs = [{"id": "X1", "tags": ["clear"], "gold": GOLD},
            {"id": "X2", "tags": ["non_claim"], "gold": dict({k: None for k in KEYS}, claim_type="not_a_claim", urgency="low")}]
    wrong = dict(GOLD, claim_type="own_damage", urgency="medium", police_report_filed=True)   # 1 invented value
    rows = {"X1": {"response": json.dumps(wrong), "latency_s": 1.0, "usage": {"prompt_tokens": 100, "completion_tokens": 50}},
            "X2": {"response": "no idea", "latency_s": 3.0, "usage": {"prompt_tokens": 100, "completion_tokens": 10}}}
    s = score_run(recs, rows, cot=False)["m"]
    assert s["claim_type_acc"] == 0.0 and s["json_valid"] == 0.5
    assert s["injury_to_high_recall"] == 0.0 and s["injury_flag_recall"] == 1.0
    assert s["hallucination_rate"] == 1.0      # X1: police gold null -> predicted True; X2 unparseable is not counted
    assert s["mean_prompt_tokens"] == 100 and s["mean_latency_s"] == 2.0
