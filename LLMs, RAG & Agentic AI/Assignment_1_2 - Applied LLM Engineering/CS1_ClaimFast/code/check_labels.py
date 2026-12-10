"""Quality check of the gold labels against the mechanical rules in the labelling guide.
Run before any prompt work: python check_labels.py   (exit code 1 if a rule is broken)"""
import re, sys
from datetime import date
from common import load, KEYS, CLAIM_TYPES, URGENCY, squash, loc_tokens

problems = []
def bad(r, msg):
    problems.append(f"{r['id']}: {msg}")

for split in ("dev", "test"):
    for r in load(split):
        g, msg = r["gold"], r["message"]
        if list(g) != KEYS:
            bad(r, "gold keys differ from the schema")
        if g["claim_type"] not in CLAIM_TYPES or g["urgency"] not in URGENCY:
            bad(r, "label outside the allowed values")
        if g["injury_reported"] is True and g["urgency"] != "high":
            bad(r, "injury reported but urgency is not high (rule U1)")
        if g["claim_type"] == "not_a_claim":
            if g["urgency"] != "low":
                bad(r, "not_a_claim must be low urgency")
            extra = [k for k in KEYS[2:] if k not in ("policy_number", "vehicle_reg_no") and g[k] is not None]
            if extra:
                bad(r, f"not_a_claim may only carry policy/reg, has {extra}")
        if g["policy_number"] is not None:
            if not re.fullmatch(r"MOT-\d{7}", g["policy_number"]):
                bad(r, "policy number not in MOT-1234567 form")
            if g["policy_number"][4:] not in re.sub(r"\D", "", msg) and g["policy_number"][4:] not in msg:
                bad(r, "policy digits not in the message")
        if g["vehicle_reg_no"] is not None and g["vehicle_reg_no"] not in squash(msg):
            bad(r, "reg no not in the message")
        if g["incident_date"] is not None and date.fromisoformat(g["incident_date"]) > date.fromisoformat(r["received_date"]):
            bad(r, "incident date after the received date")
        if g["location"] is not None:
            missing = [t for t in loc_tokens(g["location"]) if t not in msg.lower()]
            if missing:
                bad(r, f"location words not in message: {missing}")
        a = g["estimated_amount_inr"]
        if a is not None:
            digits = re.sub(r"[,\s]", "", msg.lower())
            spoken = {str(a), str(a // 1000) + "k", f"{a / 100000:g}lakh"}
            if not any(s in digits for s in spoken):
                bad(r, f"amount {a} not visible in the message")

print(f"checked {len(load('dev'))} dev + {len(load('test'))} test records, {len(problems)} problems")
print("\n".join(problems))
sys.exit(1 if problems else 0)
