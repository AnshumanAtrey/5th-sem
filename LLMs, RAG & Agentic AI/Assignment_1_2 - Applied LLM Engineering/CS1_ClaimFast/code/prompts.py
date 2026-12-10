"""Prompt library: builds prompts/*.txt from one shared instruction block plus dev-set examples, and renders a
prompt for one message. Examples come from the dev set only (never test). Run `python prompts.py` to rebuild."""
import json, sys
from common import PROMPTS, KEYS, load

VERSION = "v1.3"

INSTRUCTIONS = """You are a claims triage assistant for a motor insurer in India. Read one message (from a customer, a garage or an agent) and return its classification plus the fields the claims system needs.

LABELS
claim_type (pick exactly one):
- third_party_liability: someone outside the insured vehicle was hurt or killed, or another person's vehicle or property was damaged. This label wins over every other label. People inside the insured vehicle (driver, family, passengers) are not third parties, and another vehicle hitting the insured car is not third_party_liability on its own: the message has to say that someone outside the car was hurt or that someone else's vehicle or property was damaged.
- total_loss: the insured vehicle is described as destroyed, burnt out, written off or not worth repairing.
- theft: the whole vehicle, or a part, accessory or item inside it, was stolen. Glass broken in order to steal is still theft.
- own_damage: any other accidental damage to the insured vehicle (collision, pothole, animal, flood, falling tree, vandalism).
- glass_only: only glass (windshield, window, sunroof) is damaged and nothing was stolen. If the customer is not sure anything is missing, it is glass_only.
- not_a_claim: no new incident is being reported (renewal, NCB, documents, quotes, complaints, follow-ups on an existing claim, hypothetical questions, spam).
If two new incidents are reported, use the more serious one: third_party_liability > total_loss > theft > own_damage > glass_only. An older incident the customer is not claiming now does not count.

urgency:
- high: anyone is hurt (even a minor scratch), or the vehicle cannot be driven AND people are unsafe right now (stuck on a highway, fire, flood water).
- medium: the vehicle cannot be driven but people are safe (towed, won't start, total loss), the whole vehicle was stolen, or third-party property was damaged with no injury.
- low: everything else (drivable vehicle, glass only, stolen parts or items that leave the vehicle drivable, every not_a_claim).
Check high first, then medium, then low. Stolen parts that leave the vehicle unable to be driven make it medium, not low.

FIELDS (use only what the message states; otherwise null)
- policy_number: format MOT-1234567 in upper case. Never a claim number, FIR number, NC number or phone number.
- incident_date: YYYY-MM-DD of the incident, worked out from the received date. "today", "this morning", "woke up" = the received date; "yesterday", "last night", "kal" = 1 day before; "parso" = 2 days before; "N days back" or "N din pehle" = N days before; a weekday = the most recent such day; a day and month only = that date in the received date's year. Vague ("last week", "few days back") = null. No time reference at all = null: do not assume the incident happened on the received date.
- location: where the incident happened, as written, even when it is vague or partial (for example "at the signal"). Do not add a city that is not in the message. A garage's own address is not the incident location.
- vehicle_reg_no: the insured vehicle's registration number in upper case without spaces.
- estimated_amount_inr: integer rupees of the repair estimate, loss, stolen value or a third party's damage quote ("45k" = 45000, "1.4 lakh" = 140000, "6,80,000" = 680000, a range = the higher number). Never a premium, the IDV or a claim payout.
- injury_reported: true if anyone is hurt; false only if the message says nobody was hurt (for example "everyone is fine"); null if injuries are not mentioned at all. Silence about injuries is null, never false.
- police_report_filed: true if an FIR, police complaint, e-FIR or DD entry was filed by anyone; false if the message says it is not filed yet (for example "will go to police", "should I file?") or asks whether the police or an FIR are needed, because that means none was filed; null if the police are not mentioned at all. "Police came" on its own = null.
For not_a_claim messages fill only policy_number and vehicle_reg_no; every other field is null."""

SCHEMA = ('{"claim_type": "...", "urgency": "...", "policy_number": null, "incident_date": null, "location": null, '
          '"vehicle_reg_no": null, "estimated_amount_inr": null, "injury_reported": null, "police_report_filed": null}')

JSON_OUTPUT = f"""OUTPUT
Return ONLY one JSON object with exactly these keys and nothing else (no markdown, no ``` code fences, no explanation; start the reply with {{ and end it with }}):
{SCHEMA}"""

COT_OUTPUT = f"""OUTPUT
First reason step by step inside <reasoning> tags: what happened, whether anyone is hurt, whether the vehicle can be driven and people are safe, which label rule applies, and which fields are explicitly stated (work out the date from the received date). Then give the final JSON inside <answer> tags with exactly these keys:
<reasoning>...</reasoning>
<answer>{SCHEMA}</answer>"""

# the header marks where the examples stop: without it the model sometimes took the real message for one more
# example and asked for "a new message to classify" (v1.3, see prompts/VERSIONS.md)
TAIL = 'MESSAGE TO TRIAGE\nReceived date: {received_date}\nMessage: """{message}"""'

# nested example sets: k3 ⊂ k5 ⊂ k8, all from dev; k8 covers all six classes
K = {3: ["D01", "D02", "D03"], 5: ["D01", "D02", "D03", "D06", "D05"],
     8: ["D01", "D02", "D03", "D06", "D05", "D04", "D14", "D13"]}

# worked reasoning for prompt D (few-shot + chain-of-thought), written for the k=5 examples
REASONING = {
    "D01": "A bike hit the insured car and the rider, a third party, fell and got hurt, so third_party_liability wins. Someone is hurt, so urgency is high. Stated: policy MOT-2291847; \"21 Oct\" in a message received 2026-10-21 gives 2026-10-21; location \"Andheri flyover\" (no city added); reg MH02AB1234; \"45k\" = 45000; injury true; police not mentioned = null.",
    "D02": "The window was broken and the stereo is gone, so something was stolen: theft, not glass_only. Nobody is hurt and only an accessory was stolen, so urgency is low. \"when I woke up\" = the received date 2026-10-12; location \"outside society\"; no policy, reg or amount; injuries not mentioned = null; asking whether police are needed means no report yet = false.",
    "D03": "Asking for a renewal certificate and the NCB percentage is not a new incident: not_a_claim, urgency low. No policy number or registration is given, so every field is null.",
    "D06": "Only the windshield cracked, nothing else damaged and nothing stolen: glass_only. The car is driving fine and nobody is hurt, so urgency is low. Stated: policy MOT-3317764; \"this morning\" = the received date 2026-10-18; location \"NH48 near Gurugram toll\"; reg HR26DQ5521; no amount; injury and police not mentioned = null.",
    "D05": "The car is completely burnt: total_loss. The driver escaped and there are no injuries, and the fire is over, so people are safe but the car cannot be driven: urgency medium. Stated: policy MOT-8820461; date 14/10/2026 = 2026-10-14; location \"Ahmedabad-Vadodara expressway\"; reg GJ 01 KP 7765 = GJ01KP7765; no amount; injury false (\"no injuries\"); FIR registered = true.",
}


def _example(rec, cot=False):
    gold = json.dumps({k: rec["gold"][k] for k in KEYS}, ensure_ascii=False)
    head = f'Received date: {rec["received_date"]}\nMessage: """{rec["message"]}"""\n'
    if cot:
        return head + f"<reasoning>{REASONING[rec['id']]}</reasoning>\n<answer>{gold}</answer>"
    return head + f"Output: {gold}"


def _examples(ids, cot=False):
    dev = {r["id"]: r for r in load("dev")}
    blocks = [f"Example {i}\n" + _example(dev[x], cot) for i, x in enumerate(ids, 1)]
    return "EXAMPLES\n" + "\n\n".join(blocks)


def build():
    """Write the final prompt text files (these files are the prompt library deliverable)."""
    texts = {"zero_shot": [INSTRUCTIONS, JSON_OUTPUT, TAIL],
             "cot": [INSTRUCTIONS, COT_OUTPUT, TAIL],
             "few_shot_cot_k5": [INSTRUCTIONS, COT_OUTPUT, _examples(K[5], cot=True), TAIL]}
    for k, ids in K.items():
        texts[f"few_shot_k{k}"] = [INSTRUCTIONS, JSON_OUTPUT, _examples(ids), TAIL]
    PROMPTS.mkdir(exist_ok=True)
    for name, parts in texts.items():
        (PROMPTS / f"{name}.txt").write_text("\n\n".join(parts) + "\n")
    return sorted(texts)


PROMPT_NAMES = ["zero_shot", "few_shot_k3", "few_shot_k5", "few_shot_k8", "cot", "few_shot_cot_k5"]
LABEL = {"zero_shot": "A zero-shot", "few_shot_k3": "B few-shot k=3", "few_shot_k5": "B few-shot k=5",
         "few_shot_k8": "B few-shot k=8", "cot": "C chain-of-thought", "few_shot_cot_k5": "D few-shot+CoT k=5"}
COT_PROMPTS = {"cot", "few_shot_cot_k5"}


def fill(text, rec):
    # replace() rather than format(): the prompt itself is full of JSON braces
    return text.replace("{received_date}", rec["received_date"]).replace("{message}", rec["message"])


def render(name, rec):
    return fill((PROMPTS / f"{name}.txt").read_text(), rec)


if __name__ == "__main__":
    print("built:", ", ".join(build()))
    for n in PROMPT_NAMES:
        print(f"  {n}: {len((PROMPTS / f'{n}.txt').read_text())} chars")
    sys.exit(0)
