"""Second-person label check.

  python agreement.py make      # writes data/second_check/sheet.xlsx: 20 messages, answer columns blank, dropdowns
  python agreement.py score [who]   # compares the filled sheet with the gold labels -> data/second_check/agreement.md
                                   # who = the second labeller, written into agreement.md (default "a second person")

The second labeller reads only the labelling guide and the messages (never the gold labels)."""
import sys
from collections import Counter
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from common import CLAIM_TYPES, URGENCY, DATA, KEYS, field_correct, load, normalise

SHEET = DATA / "second_check" / "sheet.xlsx"
# 20 items (4 dev + 16 test), 3-4 per class, covering the hard tags: ambiguous theft/glass, multi-incident,
# Hinglish, forwarded chains and the traps (IDV amount, "police came", hypothetical, follow-up)
ITEMS = ["D04", "T22", "T21", "T40",  "D08", "T31", "T14",  "D02", "T12", "T20", "T44",
         "D05", "T34", "T47",  "T09", "T53", "T45",  "T35", "T39", "T33"]


def make():
    recs = {r["id"]: r for s in ("dev", "test") for r in load(s)}
    wb = Workbook(); ws = wb.active; ws.title = "label these"
    head = ["id", "received_date", "message"] + KEYS
    ws.append(head)
    for c in ws[1]:
        c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="DDE6F3")
    for i in ITEMS:
        r = recs[i]
        ws.append([i, r["received_date"], r["message"]] + [None] * len(KEYS))
    widths = [6, 12, 70, 22, 10, 15, 13, 26, 14, 12, 10, 10]
    for col, w in zip("ABCDEFGHIJKL", widths):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        row[2].alignment = Alignment(wrap_text=True, vertical="top")
    n = len(ITEMS) + 1
    for col, opts in (("D", CLAIM_TYPES), ("E", URGENCY), ("K", ["true", "false", "null"]), ("L", ["true", "false", "null"])):
        dv = DataValidation(type="list", formula1='"' + ",".join(opts) + '"', allow_blank=True)
        ws.add_data_validation(dv); dv.add(f"{col}2:{col}{n}")
    ws.freeze_panes = "D2"
    info = wb.create_sheet("how to")
    for line in ["Label each message using ONLY data/labelling_guide.pdf. Do not look at dev.jsonl / test.jsonl.",
                 "Leave a field empty or type null when the message does not state it.",
                 "Dates as YYYY-MM-DD worked out from received_date. Registration: upper case, no spaces.",
                 "Amounts: integer rupees (45k -> 45000). Then save and run: python agreement.py score"]:
        info.append([line])
    info.column_dimensions["A"].width = 110
    SHEET.parent.mkdir(exist_ok=True)
    wb.save(SHEET)
    print("wrote", SHEET)


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in set(a) | set(b)) / (n * n)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def score():
    who = sys.argv[2] if len(sys.argv) > 2 else "a second person"
    recs = {r["id"]: r for s in ("dev", "test") for r in load(s)}
    ws = load_workbook(SHEET).active
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    head = [c.value for c in ws[1]]
    filled = []
    for row in rows:
        d = dict(zip(head, row))
        if not d.get("claim_type"):
            continue
        raw = {k: (None if d.get(k) in (None, "", "null") else d.get(k)) for k in KEYS}
        filled.append((d["id"], normalise(raw)))
    if len(filled) < 20:
        sys.exit(f"only {len(filled)} of 20 rows labelled so far")
    lines = ["# second-person label check", "", f"{len(filled)} items labelled blind from the guide by {who}.", "",
             "| field | agreement |", "|---|---|"]
    dis = []
    for k in KEYS:
        ok = [field_correct(k, lab[k], recs[i]["gold"][k]) if k in KEYS[2:] else lab[k] == recs[i]["gold"][k]
              for i, lab in filled]
        lines.append(f"| {k} | {sum(ok)}/{len(ok)} ({sum(ok) / len(ok):.0%}) |")
        dis += [f"- {i} `{k}`: gold {recs[i]['gold'][k]!r} vs second {lab[k]!r}" for (i, lab), o in zip(filled, ok) if not o]
    for k in ("claim_type", "urgency"):
        a = [recs[i]["gold"][k] for i, _ in filled]; b = [lab[k] for _, lab in filled]
        lines.append(f"\nCohen's kappa `{k}` = {kappa(a, b):.2f}")
    lines += ["", "## disagreements (each one re-read against the guide)", ""] + (dis or ["none"])
    out = SHEET.with_name("agreement.md")
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    {"make": make, "score": score}[sys.argv[1] if len(sys.argv) > 1 else "make"]()
