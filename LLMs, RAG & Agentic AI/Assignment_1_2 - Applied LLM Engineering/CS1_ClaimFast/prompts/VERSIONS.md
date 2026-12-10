# prompt library · version notes

all six prompts are built by `code/prompts.py` from ONE shared instruction block (task, label rules, field rules) → the only thing that changes between A, B, C and D is the examples and/or the reasoning step. that's what makes the comparison fair.

| file | strategy | what it adds on top of the shared block |
|---|---|---|
| `zero_shot.txt` | A | nothing: definitions + schema + "return ONLY the JSON" |
| `few_shot_k3.txt` | B, k=3 | dev examples D01 (third party + injury), D02 (theft vs glass, the brief's message B), D03 (not a claim) |
| `few_shot_k5.txt` | B, k=5 | k3 + D06 (glass_only) + D05 (total_loss, agent email) |
| `few_shot_k8.txt` | B, k=8 | k5 + D04 (own_damage, Hinglish) + D14 (two incidents) + D13 (Hinglish theft, amount range). covers all 6 classes |
| `cot.txt` | C | asks for `<reasoning>` (what happened, who's hurt, drivable + safe?, which rule, which fields are stated) then `<answer>{json}</answer>`. the reasoning is stripped before parsing |
| `few_shot_cot_k5.txt` | D (optional) | C's format + the k5 examples with the reasoning written out |

the example sets are nested (k3 ⊂ k5 ⊂ k8) so "does adding examples help" is a clean question, and every example comes from dev, never test.

## v1.0 · 4 Nov 2026

first full version, written from the labelling guide before any model call. the label and field rules in the prompt are the guide's rules in model-facing wording (precedence order, injury → high, relative dates from the received date, k / lakh / range amounts, "police came" ≠ report, not_a_claim keeps only policy + reg).

every later version was tuned on dev only (20 messages, 1 run per prompt) and checked on both models: Haiku 4.5 at temperature 0 (main) and Haiku 5.5 (extension). the test set was not touched until v1.3 was frozen. how the dev numbers are scored: each prompt leaves out its own few-shot examples (it gets 100% on them, which would flatter it), and both versions are scored on the same messages, so "fixed" and "broken" are a true before/after. reproduce any row with `python code/compare_versions.py <old> <new>`; every version's prompts are in `archive/` and its dev outputs in `outputs/archive/`. dev is small, so these numbers steer the tuning; the result is the test set.

## v1.1 · 14 Nov 2026

written after the v1.0 dev run on both models. all seven changes sit in the shared block, so every prompt got the same new text → the comparison stays fair. each one sharpens a rule the guide already had, and none puts a dev answer into the prompt: the new example phrases were checked against every dev and test message, and "near my house" (test T53) and "no injuries" (T14, T38) were dropped for that reason.

| change | evidence (v1.0 dev) |
|---|---|
| people inside the insured car aren't third parties; another vehicle hitting it isn't third_party_liability on its own | D18 (car crushed by a truck, the driver's brother in ICU): all 6 prompts on Haiku 4.5 said third_party_liability, gold total_loss |
| urgency: stolen parts that leave the car drivable = low; check high → medium → low | D13 (battery + both front wheels stolen): 5 of 6 prompts on Haiku 5.5 and both CoT prompts on 4.5 said low, gold medium |
| incident_date: no time reference at all = null, never the received date | D17: all 6 prompts on Haiku 4.5 copied the received date |
| injury_reported: silence about injuries = null, never false | the most common miss: Haiku 4.5 zero-shot said false on 7 messages that never mention injuries |
| police_report_filed: asking whether the police or an FIR are needed = not filed = false | D02 ("Not sure if police needed??") and D12 came back null |
| location: keep it even when it's vague or partial | D04's "parking" dropped to null by 3 prompts |
| JSON prompts: no ``` code fences, start with { and end with } | 80 of 120 Haiku 4.5 replies were fenced although v1.0 already said "no markdown" |

→ Haiku 4.5: **28 fields fixed, 1 broken**. zero-shot 10 → 15 of 20 messages fully right, CoT 15 → 20 of 20. fences 80 → 60 of 120: the instruction helps but doesn't fix it (`parse.py` strips fences, so no score depends on them).

## v1.2 · 14 Nov 2026

one line. v1.1 said parts stolen **or damaged** so the car can't be driven → medium. "or damaged" had no v1.0 miss behind it (damage that stops the car was already medium), and it looked like the cause of v1.1's only break: few_shot_k5 on D14 (rear-ended, "Car is drivable") went low → medium. at temperature 0 one call per cell settles it: without "or damaged", k5 D14 went back to low and D13 stayed medium on zero-shot, k5 and CoT. → "Stolen parts that leave the vehicle unable to be driven make it medium, not low."

→ the full dev run taught the real lesson: k5 D14 was fixed, but k3 D14 broke instead, plus k3's D17 date, which the urgency line doesn't even touch. v1.0 → v1.2 = 29 fixed, 1 broken vs v1.1's 28 / 1 → no real difference. D14 sits on a decision boundary, and at temperature 0 any wording change reshuffles a few borderline cells. so from here versions are judged on totals, not single cells. v1.2 stays because its wording matches the evidence.

## v1.3 · 14 Nov 2026 · frozen for the test run

one line: the message block now starts with `MESSAGE TO TRIAGE`. on Haiku 5.5 the few-shot + CoT prompt sometimes replied "Please send the message you want triaged… I don't see a new message to classify yet". the real message comes after five examples in the same "Received date / Message" format with no label, so it read like a sixth example. it cost one message per dev run in v1.1 (D14) and v1.2 (D16, an injury case, so injury → high recall fell to 0.75). replayed 15 times each on Haiku 5.5:

| message (few_shot_cot_k5) | v1.2 non-answers | v1.2 replies opening with a preamble | with the header |
|---|---|---|---|
| D16 (forwarded chain) | 7/15 | 15/15 | 0/15 and 0/15 |
| D14 (two incidents) | 1/15 | 8/15 | 0/15 and 0/15 |

7/15 vs 0/15 is Fisher's exact p ≈ 0.006 → a layout bug, not sampling noise (it was first read as noise after one bad reply; the replays show it isn't). the stopping rule was set before the dev run: v1.3 is the last version, kept if the non-answers are gone and Haiku 4.5's totals don't drop beyond noise.

→ 0 non-answers and 0 preambles on both models (240 calls); Haiku 5.5 few-shot + CoT back to 1.000 on every metric. Haiku 4.5 v1.2 → v1.3: 2 fixed, 5 broken, all on the known borderline cells (D17 date, D18 type, D19 injury), the same size of reshuffle a one-line change caused in v1.2 → kept.

net effect on dev, v1.0 → v1.3:

| prompt (dev messages scored) | Haiku 4.5 msgs fully right | fixed / broken | Haiku 5.5 msgs fully right | fixed / broken |
|---|---|---|---|---|
| A zero-shot (20) | 10 → 14 | 9 / 0 | 16 → 18 | 3 / 1 |
| B few-shot k=3 (17) | 11 → 15 | 4 / 0 | 12 → 14 | 3 / 1 |
| B few-shot k=5 (15) | 10 → 13 | 4 / 1 | 12 → 13 | 1 / 0 |
| B few-shot k=8 (12) | 10 → 10 | 0 / 0 | 10 → 10 | 0 / 0 |
| C chain-of-thought (20) | 15 → 20 | 6 / 0 | 18 → 20 | 2 / 0 |
| D few-shot + CoT (15) | 12 → 15 | 3 / 0 | 12 → 15 | 3 / 0 |

the pattern worth keeping: sharper rules helped zero-shot most (9 fields fixed on Haiku 4.5) and k=8 not at all → eight worked examples had already taught those conventions, and the rules hand the same knowledge to a prompt without examples.
