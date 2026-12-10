<style>body{font-size:9.3pt} table{font-size:8.2pt} h2{margin-top:10px}</style>

# ClaimFast · zero-shot vs few-shot vs chain-of-thought for claim triage

Anshuman Atrey · 150096724029 · B.Tech CSE (Elon Musk 2024) · LLMs, RAG & Agentic AI · Assignment_1_2, case study 1 · Nov 2026

## 1. the problem

an insurer gets thousands of first-notice-of-loss messages a day (WhatsApp, email, web form), short, emotional, half Hinglish, missing details. claim handlers read each one, pick the claim type and urgency, and re-type the fields. a theft that lands in the glass queue loses 1–3 days, and an injury that isn't flagged fast is a regulatory problem. the head of claims asked one question: **which prompting strategy gives the best accuracy at an acceptable cost and speed?** → one LLM step, message in, this JSON out:

`claim_type` (own_damage · third_party_liability · theft · total_loss · glass_only · not_a_claim) · `urgency` (high · medium · low) · `policy_number` · `incident_date` · `location` · `vehicle_reg_no` · `estimated_amount_inr` · `injury_reported` · `police_report_filed` (unknown → null, never guess)

## 2. data

- **80 synthetic messages**, written to look like the brief's three samples: 20 dev (writing + tuning prompts), 60 test. no real people, policies or phone numbers.
- edge cases on purpose (test set): 14 Hinglish, 7 with typos, 5 forwarded email chains, 6 with two incidents, 8 theft-vs-glass ambiguous, 9 with missing fields, 18 with relative dates ("kal raat", "parso", "since Saturday night"), plus traps: IDV quoted as if it were a loss, a garage's own address, claim/FIR numbers next to the policy number, "police came" without a report, a hypothetical "if my car hits a bike", a health-insurance question.
- test classes: own_damage 12 · third_party 9 · theft 10 · total_loss 7 · glass_only 9 · not_a_claim 13 · urgency high 10 / medium 19 / low 31.
- **labelling guide** (1 page, `data/labelling_guide.pdf`): e.g. third-party damage wins over every other label, glass broken *to steal* is theft, any injury forces high, relative dates are resolved from the received date. `check_labels.py` re-checks every gold label against the guide's mechanical rules → 0 problems.
- **test set locked** by sha256 (`data/TEST_LOCK.txt`) before a single prompt existed. **the test set was never used to write or edit a prompt.**
- **second-labeller check** (`code/agreement.py`): 20 items (4 dev + 16 test, 3–4 per class, the hard ones on purpose: theft vs glass, two incidents, Hinglish, forwarded chains, the IDV / "police came" / hypothetical / follow-up traps) labelled blind from the guide alone → **180/180 cells agree, Cohen's κ = 1.00** for claim_type and urgency (`data/second_check/agreement.md`). the second labeller was Claude (Opus 5.5), not a person, so this proves the guide is mechanical enough to reproduce the labels, not that two humans would agree. a classmate re-labelling the same sheet is the next check.

## 3. prompts

one shared instruction block (task, label rules, field rules) for every prompt → the only thing that changes is examples and/or reasoning. that's what makes it a fair fight.

| | prompt | adds |
|---|---|---|
| A | zero-shot | definitions + schema only |
| B | few-shot k = 3 / 5 / 8 | worked dev examples, nested (k3 ⊂ k5 ⊂ k8); k8 covers all six classes, every set has a not_a_claim |
| C | chain-of-thought | `<reasoning>` (what happened, who's hurt, drivable + safe?, which rule, which fields are stated) then `<answer>{json}</answer>`; reasoning stripped before parsing |
| D | few-shot + CoT (optional) | C's format + the k5 examples with their reasoning written out |

## 4. model + protocol

`claude-haiku-4-5` (snapshot `claude-haiku-4-5-20251001`) on the Anthropic API, temperature 0, thinking off, on purpose: with built-in reasoning on, "zero-shot vs chain-of-thought" stops being a real comparison, so the only reasoning happens when a CoT prompt asks for it. temperature 0 only works on API version `2023-06-01` (the newer default version rejects sampling parameters, and the newer Haiku 5.5 rejects any non-default temperature at all) → that's why the main run is on 4.5. max 300 output tokens (900 for C and D), same 60 test messages for every prompt, **3 runs each** → 1,080 test calls. every raw response is logged with token counts, latency, its request id and the rate-limit headers (`outputs/raw/`). cost uses Anthropic's list price for Haiku 4.5 ($1 / 1M input, $5 / 1M output tokens).

extension → the same 6 prompts on `claude-haiku-5-5` (thinking off, sampling at the API defaults because it won't take temperature 0), to see if prompt engineering still matters on a stronger model (`outputs/extension_haiku-5-5/`).

## 5. tuning the prompts (dev only)

four versions, all tuned on the 20 dev messages and checked on both models; full log with the evidence for every change in `prompts/VERSIONS.md`, reproducible with `code/compare_versions.py`. dev is scored with each few-shot prompt **leaving out its own examples** (a prompt gets 100% on the messages it was shown, which flattered B by up to 8 messages).

- **v1.1**: 7 rule sharpenings in the shared block (people inside the car aren't third parties, stolen parts that leave the car drivable = low urgency, no time reference = null date, silence about injuries = null, asking about police = not filed, keep vague locations, no code fences) → Haiku 4.5 dev: 28 fields fixed, 1 broken.
- **v1.2**: one line. dropping an unbacked "or damaged" fixed the 1 break but broke a different prompt instead → at temperature 0 any wording change reshuffles a few borderline cells, so versions are judged on totals, never single cells.
- **v1.3**: a `MESSAGE TO TRIAGE` header. the few-shot + CoT prompt sometimes took the real message for one more example and asked "please send the message" (D16: 7 of 15 replays on v1.2, 0 of 15 with the header).
- stopping rule set before the last dev run: v1.3 is final if the non-answers are gone and nothing drops beyond noise → frozen, then the test set ran once.

## 6. results (test set: 60 messages × 3 runs, Haiku 4.5, temperature 0)

| | prompt | type acc | urgency acc | extraction F1 | hallucination | **fully correct** | run agreement | latency mean / p95 | $ / 1k msgs |
|---|---|---|---|---|---|---|---|---|---|
| A | zero-shot | **1.000** | 0.933 | 0.975 | 0.038 | 0.767 | **1.000** | 1.36 / 1.48 s | **1.73** |
| B | few-shot k=3 | 0.983 | 0.956 | 0.973 | 0.027 | 0.772 | 0.967 | 1.35 / 1.50 s | 2.15 |
| B | few-shot k=5 | 0.983 | 0.933 | 0.966 | 0.027 | 0.733 | 1.000 | 1.32 / 1.47 s | 2.56 |
| B | few-shot k=8 | 0.983 | 0.967 | 0.973 | 0.022 | 0.817 | 0.983 | 1.32 / 1.48 s | 3.13 |
| C | chain-of-thought | **1.000** | **1.000** | **0.995** | 0.005 | **0.961** | 0.933 | 5.40 / 7.27 s | 3.85 |
| D | few-shot + CoT | **1.000** | **1.000** | 0.985 | **0.000** | 0.917 | 0.983 | 3.97 / 5.77 s | 4.34 |

every prompt: **100% valid JSON**, **100% recall on injuries and on high-urgency cases** (9 injury, 10 high-urgency messages). fully correct = all 9 fields right. run agreement = share of messages whose parsed JSON is identical across the 3 runs.

<div class="figrow"><img src="figures/cost_vs_quality.png"><img src="figures/fewshot_curve.png"></div>
<p class="caption">left: what each strategy costs vs what it gets fully right. right: adding examples doesn't keep helping (y-axis zoomed, it doesn't start at 0).</p>

**temperature 0 isn't fully deterministic**: byte-identical replies across the 3 runs for 57–59 of 60 messages on A/B, but only 47 (C) and 43 (D) → the long reasoning drifts, and C has the lowest JSON agreement (0.933) while being the most accurate.

## 7. the brief's four questions

**does few-shot beat zero-shot, and does it keep improving from 3 to 5 to 8?** not after the rule fixes. fully correct: A 0.767 vs B 0.772 / 0.733 / 0.817 → only k=8 is ahead, by 3 messages out of 60, at 1.8× the cost. type accuracy even drops 1.000 → 0.983 (an example overruling a written rule, see §8). 3 → 5 → 8 is **flat**: urgency 0.956 → 0.933 → 0.967 is noise, not a trend, while cost grows with every example. on dev, before v1.1, few-shot clearly won (6 → 10 of 12 clean messages fully right); once the rules were written into the instructions, zero-shot caught up → the examples were mostly teaching conventions, and writing the convention down is cheaper.

**does chain-of-thought help the ambiguous theft/glass and multi-incident cases, and is the extra cost justified?** theft vs glass (8 messages): fully correct **A 0.38 · B 0.50 (every k) · C 1.00** · D 0.75. multi-incident (6 messages): already 1.00 for every prompt except k=5, so CoT adds nothing there. relative dates (18 messages): C 1.00 vs A 0.72. → **yes, justified**: C removes exactly the error the business cares about most (a theft sitting in the glass queue for days), for +$2.11 per 1,000 messages (+122%) and +4 s.

**which strategy would i ship for 5,000 messages a day?** **C on Haiku 4.5, temperature 0, snapshot pinned**: 96% fully correct, every claim type and urgency right, every injury caught, **≈ $19 a day**. 5.4 s mean / 7.3 s p95 is fine for a triage queue. i'd change my mind if:

- the reply has to come back in under ~2 s (a live chat) → A plus human review of theft/glass and weekday dates;
- volume grows 10× or the budget is tight → C on Haiku 5.5: 97.8% fully correct, every injury caught, $0.39 per 1,000 (10× cheaper), 2.4 s, but no temperature 0, so lower run agreement (0.83) and it needs the review net below;
- a new model version comes out → re-run the locked test set first, switch only if it matches C on injuries and on theft/glass.

**what before production?**

- **human review rules**: anything with injury = true or urgency = high goes to a person no matter what (9 injury cases is too small a sample to trust 100% recall); theft vs glass_only; dates worked out from a weekday or "overnight"; large amounts.
- **confidence**: the model's own confidence isn't calibrated → use disagreement instead. run A (1.4 s, cheap) next to C and send every field where they disagree, and every reply that fails the schema, to a human.
- **fix in code what the model can't do**: print the received date's weekday in the prompt (that alone kills the weekday cluster in §8); keep normalising reg numbers and amounts in code.
- **monitoring**: JSON validity, null rate per field (a jump = drift), claim-type and urgency mix, human-override rate per field; re-run the locked 60-message test set weekly as a regression test; alert if the model snapshot changes.
- **cost**: prompt caching won't help on Haiku 4.5 (its minimum cacheable prefix is 4,096 tokens, these prompts are ~1,200–2,600); on Haiku 5.5 (minimum 512) the shared instructions would cache.
- **privacy**: messages carry names, phone and reg numbers → mask what triage doesn't need before the API call and put a retention limit on the logs.

## 8. error analysis (`error_analysis.xlsx`)

| prompt | failures, test run 1 | hallucinated value | missing field | ambiguity | wrong value | format break |
|---|---|---|---|---|---|---|
| A zero-shot | 14 | 7 | 1 | 3 | 3 | 0 |
| B k=3 | 14 | 5 | 2 | 2 | 5 | 0 |
| B k=5 | 16 | 5 | 1 | 3 | 7 | 0 |
| B k=8 | 12 | 4 | 1 | 2 | 5 | 0 |
| C chain-of-thought | 2 (+1 only in run 3) | 1 | 1 | 0 | 0 | 0 |
| D few-shot + CoT | 5 | 0 | 3 | 0 | 2 | 0 |

reasoning swaps invented values for cautious nulls (A: 7 hallucinations, D: 0 hallucinations but 3 missing fields). every failure in the sheet has a note written while reading it. what they cluster into:

- **no time given → the received date** (T42, T43, T53, T59): JSON-only prompts still stamp today's date on undated messages. CoT obeys the null rule, but over-applies it to an emergency happening right now ("we are stuck on the shoulder", T30) → the rule needs "happening right now = the received date".
- **weekday arithmetic** (T18, T25, T29): "on Tuesday" from a Friday. D's reasoning calls 27 Oct "a Monday" (it's a Tuesday) → the model doesn't know which weekday the received date is. fix: compute it in code.
- **stolen items rated medium** (T04, T12, T50): laptop bag, music system, airbag unit, all with the car drivable → low. JSON-only prompts mostly say medium (on T12 only zero-shot does), both CoT prompts walk the rule and get low.
- **examples beat the written rule**: T47 (car crushed under a truck, the people inside hurt) → zero-shot and CoT say total_loss, every few-shot prompt says third_party: their D01 example (bike rider hurt = third party) matches "truck + injuries". T05: k=3's only not_a_claim example had no fields, so k=3 nulled a reg number the rules say to keep.
- **language traps**: "the body is fine" (the car's bodywork → read as nobody hurt, T51), "gaadi safe jagah pe hai" (the *car* is parked safely, T06), "collision with a wall" → location "wall" (T22), "aag lag gayi" (fire, but yesterday, everyone safe → medium, T08).

the brief asks for ≥ 15 failures per prompt. at temperature 0 the **same cells fail in all 3 runs** (A's 42 failure instances are the same 14 cells × 3), so the sheet lists distinct failures: 16 for k=5, 12–14 for A and the other B prompts, and only 3 and 5 for C and D. they simply don't make 15 mistakes, and padding with repeats or dev failures would fake the analysis.

## 9. extension: the same prompts on a stronger model (Haiku 5.5)

| prompt | fully correct (4.5 → 5.5) | injury → high recall (5.5) | run agreement (5.5) | $ / 1k (5.5) |
|---|---|---|---|---|
| A zero-shot | 0.767 → **0.944** | 0.889 | 0.933 | 0.22 |
| B k=3 / 5 / 8 | 0.77 / 0.73 / 0.82 → 0.87 / 0.88 / 0.86 | 0.889 | 0.88 / 0.93 / 0.93 | 0.27 / 0.33 / 0.40 |
| C chain-of-thought | 0.961 → **0.978** | **1.000** | 0.833 | 0.39 |
| D few-shot + CoT | 0.917 → 0.950 | **1.000** | 0.817 | 0.51 |

- the stronger model lifts zero-shot most, so **prompt choice matters less overall**, and **few-shot now hurts**: every B prompt lands below zero-shot (examples act as a bias, not a teacher).
- **but the safety gap survives**: T27 (carjacked at knifepoint, "I have a cut on my hand") → every non-CoT prompt said medium in all 3 runs (12 of 12), applying "whole vehicle stolen = medium" and skipping "anyone hurt = high". both CoT prompts said high. on a stronger model, chain-of-thought still catches the knife wound.
- 10× cheaper and 2× faster than 4.5, but it can't run at temperature 0, so run agreement drops to 0.82–0.93.

## 10. limitations

- **small test set**: 60 messages, so one message = 1.7 points. gaps between A and B (1–3 messages) are within noise; the gaps i lean on are large (theft/glass 0.38 → 1.00) or safety-critical (T27).
- **synthetic data, labelled by me** with the guide; real traffic will be messier. second-labeller check (a model, not a person): see §2.
- **temperature 0 isn't deterministic** (43–59 of 60 replies identical across runs), and CoT drifts most.
- **four prompt versions tuned on 20 dev messages** can fit dev → kept honest by the sha256-locked test set, leak-free dev scoring and a stopping rule fixed before the last run. v1.1's own side effect shows up on test (T30).
- **one model family**: Haiku 4.5 was picked because it accepts temperature 0, not because it's the best triage model. cost is list price with no batching or caching; latency is from one machine in India, calls in sequence.

## demo: one message through every prompt

<img src="../demo/demo_T04.png" style="width:86%; display:block; margin:0 auto">
<p class="caption">T04, the test message the prompts disagree on most (logged run 1, no new API calls; <code>demo/demo_T04.html</code>). C is the only prompt with all 9 fields right; A and B rate the stolen airbag unit medium although the car is "still drivable"; B and D get "overnight" wrong; D talks itself out of a wrong urgency mid-reasoning ("Actually, let me reconsider").</p>
