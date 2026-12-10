"""Error analysis sheet: every failure on the test set (run 1), grouped by cause, with a proposed fix and the
note written while reading it (error_notes.json).  python errors.py   ->  ../error_analysis.xlsx"""
import csv, json
from collections import Counter, defaultdict
from datetime import date
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from common import OUTPUTS, ROOT, load
from parse import parse
from prompts import PROMPT_NAMES, COT_PROMPTS, LABEL

CAUSES = ["format break", "hallucinated value", "missing field", "ambiguity", "wrong value"]
HARD = {"ambiguous_theft_glass", "multi_incident", "precedence", "police_came_trap", "hypothetical_trap",
        "injury_trap", "followup", "location_trap", "idv_trap"}
NOTES = ROOT / "code" / "error_notes.json"

FIX = {
    ("format break", None): "Repair-and-retry once on invalid JSON; Anthropic structured outputs (output_config.format with the JSON schema) for A/B.",
    ("hallucinated value", "police_report_filed"): "Rule + example: 'police came' or 'will go to police' is not a filed report; null unless FIR/complaint stated.",
    ("hallucinated value", "injury_reported"): "Example where injuries are not mentioned -> null (only 'nobody hurt' gives false).",
    ("hallucinated value", "incident_date"): "Date only when the message pins a day; vague or missing -> null. Add a no-date example.",
    ("hallucinated value", "location"): "Location only if the incident place is named; a garage's address is not it.",
    ("hallucinated value", "estimated_amount_inr"): "List the amounts to ignore (IDV, premium, payout, follow-up estimates on old claims).",
    ("hallucinated value", "policy_number"): "Only MOT- numbers; never CLM/FIR/NC/phone. Validate with a regex after parsing.",
    ("hallucinated value", "vehicle_reg_no"): "Only the insured vehicle's reg; validate Indian reg format after parsing.",
    ("missing field", "incident_date"): "Resolve relative dates in code (today/kal/parso/weekday) and pass the resolved date in.",
    ("missing field", "estimated_amount_inr"): "Show k / lakh / range / Indian comma conversions in an example.",
    ("missing field", None): "Few-shot example with this field filled from similar wording.",
    ("ambiguity", "claim_type"): "Keep the 'glass broken to steal = theft' and precedence examples; send low-confidence or multi-incident cases to human review.",
    ("ambiguity", "urgency"): "Restate 'any injury forces high'; human review when the label and urgency disagree with the injury flag.",
    ("wrong value", "incident_date"): "Small models do weak date arithmetic: pre-compute candidate dates in code.",
    ("wrong value", "location"): "Ask for the shortest place span; strip filler in post-processing.",
    ("wrong value", "estimated_amount_inr"): "Post-process amounts with a regex normaliser (k, lakh, ranges).",
    ("wrong value", "claim_type"): "Restate the label definitions with a contrasting example pair.",
    ("wrong value", "urgency"): "Spell out medium vs low (towed / won't start / whole vehicle stolen = medium).",
    ("wrong value", None): "Add a contrasting example; validate the value against the message text after parsing.",
}


def classify(field, gold, pred, json_ok, tags):
    if not json_ok:
        return "format break", "no parseable JSON in the reply"
    if isinstance(pred, str) and pred.startswith("INVALID"):
        return "format break", f"value in the wrong type/format: {pred[8:]!r}"
    if field in ("claim_type", "urgency"):
        if pred == "INVALID":
            return "format break", "label outside the allowed set"
        if HARD & set(tags):
            return "ambiguity", f"{gold} -> {pred} ({', '.join(sorted(HARD & set(tags)))})"
        return "wrong value", f"label rule misapplied: {gold} -> {pred}"
    if gold is None and pred is not None:
        return "hallucinated value", f"returned {pred!r} but the message doesn't state it"
    if gold is not None and pred is None:
        return "missing field", f"missed {gold!r}"
    if field == "incident_date":
        try:
            d = (date.fromisoformat(pred) - date.fromisoformat(gold)).days
            return "wrong value", f"date off by {d:+d} day(s): {pred} vs {gold}"
        except ValueError:
            pass
    return "wrong value", f"{pred!r} vs gold {gold!r}"


def fix_for(cause, field):
    return FIX.get((cause, field)) or FIX.get((cause, None)) or FIX[("wrong value", None)]


def main():
    recs = {r["id"]: r for r in load("test")}
    notes = json.loads(NOTES.read_text()) if NOTES.exists() else {}
    rows = list(csv.DictReader((OUTPUTS / "metrics" / "per_message.csv").open()))
    fails = defaultdict(list)
    broken = set()
    for r in rows:
        if r["correct"] == "1":
            continue
        key = (r["prompt"], int(r["run"]))
        if r["json_ok"] == "0":               # an unparseable reply is ONE format-break failure, not nine field errors
            if (key, r["id"]) in broken:
                continue
            broken.add((key, r["id"]))
            r = dict(r, field="(whole reply)", gold="null", pred="null")
        fails[key].append(r)
    wb = Workbook(); summ = wb.active; summ.title = "summary"
    summ.append(["prompt", "failures (run 1)", "messages with >=1 failure"] + CAUSES)
    sheets = {}
    for p in PROMPT_NAMES:
        run1 = fails.get((p, 1), [])
        if not run1 and (p, 2) not in fails:
            continue
        raw = {json.loads(l)["id"]: json.loads(l) for l in (OUTPUTS / "raw" / p / "test_run1.jsonl").read_text().splitlines()}
        picked = list(run1)
        for k in (2, 3):                     # top up to 15 with failures that only showed up in later runs
            if len(picked) >= 15:
                break
            seen = {(f["id"], f["field"]) for f in picked}
            picked += [f for f in fails.get((p, k), []) if (f["id"], f["field"]) not in seen][:15 - len(picked)]
        ws = wb.create_sheet(p[:31]); sheets[p] = ws
        ws.append(["run", "id", "field", "gold", "predicted", "cause", "detail", "proposed fix", "note (from reading it)",
                   "tags", "message", "model output (reasoning for CoT)"])
        counts = Counter()
        out = []
        for f in picked:
            gold, pred = json.loads(f["gold"]), json.loads(f["pred"])
            cause, detail = classify(f["field"], gold, pred, f["json_ok"] == "1", f["tags"].split())
            if int(f["run"]) == 1:
                counts[cause] += 1
            resp = raw[f["id"]]["response"] if int(f["run"]) == 1 else ""
            shown = (parse(resp, p in COT_PROMPTS)["reasoning"] or resp) if resp else "(see raw/ file for this run)"
            out.append([int(f["run"]), f["id"], f["field"], json.dumps(gold, ensure_ascii=False), json.dumps(pred, ensure_ascii=False),
                        cause, detail, fix_for(cause, f["field"]), notes.get(f"{p}|{f['id']}|{f['field']}", ""),
                        f["tags"], recs[f["id"]]["message"][:400], shown[:600]])
        out.sort(key=lambda r: (CAUSES.index(r[5]), r[0], r[1], r[2]))
        for r in out:
            ws.append(r)
        summ.append([LABEL[p], len(run1), len({f["id"] for f in run1})] + [counts[c] for c in CAUSES])
    for ws in [summ] + list(sheets.values()):
        for c in ws[1]:
            c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="DDE6F3")
        ws.freeze_panes = "A2"
    for ws in sheets.values():
        for col, w in zip("ABCDEFGHIJKL", [5, 6, 20, 24, 24, 18, 42, 48, 48, 30, 60, 70]):
            ws.column_dimensions[col].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in zip("ABCDEFGH", [22, 16, 24, 14, 18, 14, 12, 12]):
        summ.column_dimensions[col].width = w
    summ.append([])
    summ.append(["causes follow the brief: format break, hallucinated value, missing field, ambiguity (hard-tagged messages),"
                 " plus wrong value (stated but wrong). One row = one wrong field of one message."])
    path = ROOT / "error_analysis.xlsx"
    wb.save(path)
    print("wrote", path)
    for r in summ.iter_rows(min_row=1, max_row=len(sheets) + 1, values_only=True):
        print("  ", r)


if __name__ == "__main__":
    main()
