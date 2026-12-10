<style>body{font-size:9pt;line-height:1.32} table{font-size:8.1pt} h2{margin-top:9px}</style>

# ClaimFast labelling guide (v1.0, 4 Nov 2026)

one message → one claim_type, one urgency, 7 fields. label only what the message says. if it isn't stated → `null`. never guess.

## claim_type (pick one)

| label | rule |
|---|---|
| `third_party_liability` | someone **outside** the insured vehicle got hurt, or their vehicle / property got damaged. wins over every other label |
| `total_loss` | insured vehicle described as destroyed, burnt out, written off or "not worth repairing" (garage / surveyor says so) |
| `theft` | whole vehicle, a part, an accessory or anything inside was stolen. glass broken **to steal** → still theft |
| `own_damage` | any other accidental damage to the insured vehicle (collision, pothole, animal, flood, falling tree, vandalism) |
| `glass_only` | only glass broken and nothing stolen. "not sure if anything is missing" → still glass_only |
| `not_a_claim` | no new incident: renewal, NCB, documents, quotes, complaints, follow-ups on an existing claim, hypotheticals, spam |

two **new** incidents in one message → pick the more serious: third_party_liability > total_loss > theft > own_damage > glass_only. an older incident the customer isn't claiming now doesn't count.

## urgency

- **high** → anyone hurt, even scratches (any mention of injury forces high) · or can't drive **and** unsafe right now (stuck on a highway at night, fire, flood water)
- **medium** → can't drive but safe (towed, won't start, total loss) · whole vehicle stolen · third-party property damaged with no injury
- **low** → everything else: drivable, glass only, stolen parts / items, every not_a_claim

## fields

| field | rule |
|---|---|
| `policy_number` | `MOT-1234567`, upper case ("mot 2291847" → `MOT-2291847`). never a claim, FIR, NC or phone number |
| `incident_date` | `YYYY-MM-DD`, worked out from the received date: today / this morning / woke up → received date · yesterday / last night / kal → −1 day · parso → −2 · "3 din pehle" / "2 days back" → −3 / −2 · weekday → the most recent one · day + month → that date in the received year · vague ("last week", "few days back") → null |
| `location` | where it happened, as written. no city that isn't in the message. a garage's own address isn't the incident location |
| `vehicle_reg_no` | the insured vehicle only, upper case, no spaces ("mh 02 ab 1234" → `MH02AB1234`) |
| `estimated_amount_inr` | integer rupees of the repair estimate, loss, stolen value or a third party's damage quote: 45k → 45000 · 1.4 lakh → 140000 · 6,80,000 → 680000 · range → the higher number. never premium, IDV or a claim payout |
| `injury_reported` | true → anyone hurt · false → message says nobody was hurt ("all safe", "sab safe hai", "I'm okay") · null → not mentioned |
| `police_report_filed` | true → FIR / police complaint / e-FIR / DD entry filed (by anyone) · false → not filed yet ("will go to police", "should I file?", "FIR abhi nahi kiya") · null → not mentioned. "police came to the spot" alone → null |

for `not_a_claim` only `policy_number` and `vehicle_reg_no` can be filled, everything else is null.

## process

- 80 synthetic messages (no real people, policies or phone numbers), labelled with this guide → 20 dev (prompt writing + tuning) + 60 test (locked by sha256 in `TEST_LOCK.txt` before any prompt existed)
- `code/check_labels.py` re-checks every gold label against the mechanical rules above (injury → high, values actually present in the message, dates not after the received date...)
- second-person check: 20 items labelled blind from `second_check/sheet.csv`, agreement + Cohen's kappa from `code/agreement.py`
- one deliberate difference from the brief's sample output: it writes location `"Andheri flyover, Mumbai"`, but "Mumbai" isn't in the message → by the never-guess rule our gold is `"Andheri flyover"`
