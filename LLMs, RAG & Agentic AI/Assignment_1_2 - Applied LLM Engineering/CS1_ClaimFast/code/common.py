"""Shared bits for ClaimFast: paths, the output schema, data loading and value normalisation."""
import json, os, re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # CS1_ClaimFast/
DATA, PROMPTS = ROOT / "data", ROOT / "prompts"
OUTPUTS = Path(os.environ.get("CLAIMFAST_OUTPUTS", ROOT / "outputs"))   # override only for dry runs

CLAIM_TYPES = ["own_damage", "third_party_liability", "theft", "total_loss", "glass_only", "not_a_claim"]
URGENCY = ["high", "medium", "low"]
FIELDS = ["policy_number", "incident_date", "location", "vehicle_reg_no", "estimated_amount_inr",
          "injury_reported", "police_report_filed"]
KEYS = ["claim_type", "urgency"] + FIELDS


def load(split):
    return [json.loads(l) for l in (DATA / f"{split}.jsonl").read_text().splitlines() if l.strip()]


def squash(s):
    """Upper case, letters and digits only: 'mh 02 ab-1234' -> 'MH02AB1234'."""
    return re.sub(r"[^A-Z0-9]", "", str(s).upper())


def norm_policy(v):
    if v is None:
        return None
    s = squash(v)
    m = re.fullmatch(r"MOT(\d{7})", s)
    return f"MOT-{m.group(1)}" if m else s


def norm_reg(v):
    return None if v is None else squash(v)


def norm_date(v):
    if v is None:
        return None
    try:
        return date.fromisoformat(str(v).strip()).isoformat()
    except ValueError:
        return f"INVALID:{v}"


def norm_amount(v):
    if v is None or isinstance(v, bool):
        return None if v is None else f"INVALID:{v}"
    if isinstance(v, (int, float)):
        return int(v) if float(v).is_integer() else f"INVALID:{v}"
    s = str(v).replace(",", "").strip().lower()
    return int(s) if s.isdigit() else f"INVALID:{v}"


def norm_bool(v):
    if v is None or isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    return {"true": True, "false": False, "null": None, "none": None}.get(s, f"INVALID:{v}")


# place words that carry no location meaning ("near", Hinglish postpositions...)
LOC_STOP = set("near at on in the of my our a an to from by outside inside opposite behind ke ki ka mein me se pe par paas"
               " wala wali area".split())


def loc_tokens(v):
    return [t for t in re.findall(r"[a-z0-9]+", str(v).lower()) if t not in LOC_STOP]


def loc_f1(pred, gold):
    """Token F1 between two location strings after dropping filler words."""
    p, g = loc_tokens(pred), loc_tokens(gold)
    if not p or not g:
        return float(p == g)
    common = sum(min(p.count(t), g.count(t)) for t in set(p))
    if common == 0:
        return 0.0
    prec, rec = common / len(p), common / len(g)
    return 2 * prec * rec / (prec + rec)


def normalise(pred):
    """Model output dict -> comparable values (unknown/garbage values become 'INVALID:...')."""
    out = {"claim_type": pred.get("claim_type"), "urgency": pred.get("urgency")}
    for k in ("claim_type", "urgency"):
        if isinstance(out[k], str):
            out[k] = out[k].strip().lower()
    out["policy_number"] = norm_policy(pred.get("policy_number"))
    out["incident_date"] = norm_date(pred.get("incident_date"))
    loc = pred.get("location")
    out["location"] = None if loc in (None, "") else str(loc).strip()
    out["vehicle_reg_no"] = norm_reg(pred.get("vehicle_reg_no"))
    out["estimated_amount_inr"] = norm_amount(pred.get("estimated_amount_inr"))
    out["injury_reported"] = norm_bool(pred.get("injury_reported"))
    out["police_report_filed"] = norm_bool(pred.get("police_report_filed"))
    return out


def field_correct(field, pred_v, gold_v):
    if field == "location":
        if pred_v is None or gold_v is None:
            return pred_v is None and gold_v is None
        return loc_f1(pred_v, gold_v) >= 0.5
    return pred_v == gold_v
