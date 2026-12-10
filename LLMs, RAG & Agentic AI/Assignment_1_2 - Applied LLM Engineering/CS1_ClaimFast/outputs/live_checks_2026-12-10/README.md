# Live checks, 10 Dec 2026 (Claude Haiku 5.5, the cheapest model)

Run with a new API key after the 14 Nov experiment. Nothing in `outputs/` outside this folder was touched, and the submitted ZIP was built before these checks. Total spend: about $0.38 over 1,219 calls, all from the free promotional credit.

## 1. Replication of the Haiku 5.5 extension (`replication/`)

Same 6 prompts (identical `prompt_sha256` to 14 Nov), same settings (thinking off, effort medium), same locked 60-message test set, 3 runs, 1,080 calls.

| prompt | fully correct 14 Nov → 10 Dec | JSON valid 10 Dec | T27 urgency 10 Dec (gold: high) |
|---|---|---|---|
| zero_shot | 0.944 → 0.906 | 1.000 | medium ×3 |
| few_shot_k3 | 0.872 → 0.872 | 1.000 | medium ×3 |
| few_shot_k5 | 0.878 → 0.922 | 1.000 | medium ×3 |
| few_shot_k8 | 0.856 → 0.856 | 1.000 | medium ×3 |
| cot | 0.978 → 0.617 | 0.628 | high, high, refused |
| few_shot_cot_k5 | 0.950 → 0.061 | 0.061 | refused ×3 |

- **The non-CoT results replicate within run-to-run noise.** Few-shot still gives no reliable gain over zero-shot. The T27 safety miss (injury reported, urgency rated medium) reproduces in 12 of 12 non-CoT replies.
- **The CoT prompts are now refused.** Prompt C: 67/180 replies refused (9, 30 and 28 per run). Prompt D: 169/180 refused. On 14 Nov there were 0 refusals. Each refusal is `stop_reason: "refusal"` with `stop_details.category: "reasoning_extraction"` ("seems to violate Anthropic's Terms of Service restrictions on reverse engineering or duplicating model outputs"), confirmed with a live probe on T02. Haiku 5.5's safety classifiers block prompts that ask for visible step-by-step reasoning in a fixed format, so the 14 Nov CoT numbers on Haiku 5.5 can't be reproduced today.

## 2. The model's own thinking instead of a CoT prompt (`thinking_on_low/`, `thinking_on_medium/`)

zero_shot prompt with adaptive thinking ON (the reasoning stays inside the model and isn't returned), 60 test messages, 1 run each.

| setup | fully correct | urgency acc | injury→high recall | T27 | refusals | $/1k | latency |
|---|---|---|---|---|---|---|---|
| zero_shot, thinking off | 0.906 | 0.967 | 0.889 | medium | 0 | 0.220 | 1.29 s |
| zero_shot + own thinking, effort low | 0.950 | 0.983 | 0.889 | medium | 0 | 0.294 | 1.81 s |
| **zero_shot + own thinking, effort medium** | **0.967** | **1.000** | **1.000** | **high** | **0** | 0.322 | 2.10 s |
| cot prompt, thinking off (10 Dec) | 0.617 | 0.628 | 0.667 | high/high/refused | 67/180 | 0.311 | 2.21 s |

On Haiku 5.5 today, adaptive thinking at effort `medium` does what the CoT prompt used to do: every urgency and every injury is right, there are no refusals, and it's cheaper than the 14 Nov CoT ($0.385/1k, 2.42 s). Effort `low` is not safe: it still misses T27. This is one run of 60 messages, so treat it as a strong indication, not a final number.

## 3. Six messages never seen before (`unseen_messages.jsonl`)

Written and hand-labelled from the guide before any call. Each has one trap: a knife carjacking with a small cut, IDV quoted next to a total loss, a hypothetical, a garage's own address, two incidents where the third party's damage wins, and "not sure if anything was stolen" plus "should I file a complaint?".

- prompt A zero-shot: 53/54 cells. The one miss is the T27 pattern on new text: `injury_reported: true` but urgency `medium`.
- prompt C CoT: 54/54 cells (these 6 calls weren't refused).

Six messages is anecdotal: it shows the failure mode generalises, not a rate.

## Scripts

`run.py` and `metrics.py` with `CLAIMFAST_MODEL=claude-haiku-5-5 CLAIMFAST_OUTPUTS=<folder>`. The thinking runs patch `llm.THINKING`, `llm._M["effort"]` and `run.DEFAULT_MAX` (4,000, because thinking counts toward `max_tokens`) at runtime, so the project code is unchanged. The run settings are recorded in each folder's `run_config_test.json`.
