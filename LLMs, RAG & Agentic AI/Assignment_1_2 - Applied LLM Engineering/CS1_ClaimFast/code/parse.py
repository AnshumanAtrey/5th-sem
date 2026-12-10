"""Turn a raw model response into the claim JSON: strip chain-of-thought, pull out the JSON object,
check it against the schema, and normalise values for scoring."""
import json, re
from common import CLAIM_TYPES, URGENCY, KEYS, normalise

DEC = json.JSONDecoder()


def _objects(text):
    """Every JSON object that can be decoded from the text, in order of appearance."""
    out, i = [], text.find("{")
    while i != -1:
        try:
            obj, end = DEC.raw_decode(text, i)
            if isinstance(obj, dict):
                out.append(obj)
            i = text.find("{", end)
        except json.JSONDecodeError:
            i = text.find("{", i + 1)
    return out


def parse(text, cot=False):
    """-> dict(json_ok, schema_ok, format_ok, raw, pred, reasoning, problems)."""
    res = {"json_ok": False, "schema_ok": False, "format_ok": False, "raw": None, "pred": None,
           "reasoning": None, "problems": []}
    t = (text or "").strip()
    m = re.search(r"<reasoning>(.*?)</reasoning>", t, re.S | re.I)
    if m:
        res["reasoning"] = m.group(1).strip()
    body = t
    if cot:
        a = re.search(r"<answer>(.*?)(?:</answer>|$)", t, re.S | re.I)
        res["format_ok"] = bool(m and a and "</answer>" in t.lower())
        body = a.group(1) if a else re.sub(r"<reasoning>.*?</reasoning>", "", t, flags=re.S | re.I)
    body = re.sub(r"```(?:json)?", "", body).strip()
    if not cot:
        try:   # format_ok for A/B = the whole reply is exactly one JSON object
            res["format_ok"] = isinstance(json.loads(body), dict)
        except json.JSONDecodeError:
            res["format_ok"] = False
    objs = _objects(body)
    if not objs:
        res["problems"].append("no JSON object")
        return res
    raw = next((o for o in reversed(objs) if "claim_type" in o), objs[-1])
    res["json_ok"], res["raw"] = True, raw
    missing = [k for k in KEYS if k not in raw]
    if missing:
        res["problems"].append(f"missing keys {missing}")
    if raw.get("claim_type") not in CLAIM_TYPES:
        res["problems"].append(f"claim_type {raw.get('claim_type')!r} not allowed")
    if raw.get("urgency") not in URGENCY:
        res["problems"].append(f"urgency {raw.get('urgency')!r} not allowed")
    pred = normalise(raw)
    for k in KEYS[2:]:
        if isinstance(pred[k], str) and pred[k].startswith("INVALID:"):
            res["problems"].append(f"{k} has wrong type/format {raw.get(k)!r}")
    if raw.get("estimated_amount_inr") is not None and not isinstance(raw.get("estimated_amount_inr"), int):
        res["problems"].append("estimated_amount_inr not an integer")
    for k in ("injury_reported", "police_report_filed"):
        if raw.get(k) is not None and not isinstance(raw.get(k), bool):
            res["problems"].append(f"{k} not a boolean")
    res["schema_ok"] = not res["problems"]
    res["pred"] = pred
    return res
