# ClaimFast · code

zero-shot vs few-shot vs chain-of-thought for motor-claim triage + extraction.
one model (`claude-haiku-4-5` on the Anthropic API) at temperature 0 with thinking switched off, same 60 locked test messages for every prompt, 3 runs each. extension: the same prompts on the newer `claude-haiku-5-5`.

## setup (≈5 min)

```bash
cd CS1_ClaimFast/code
python3 -m venv .venv && source .venv/bin/activate      # or: uv venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../../.env.example ../../.env                         # then paste your key from https://console.anthropic.com/settings/keys
```

the key is read from `ANTHROPIC_API_KEY` or the first `.env` found walking up from this folder. nothing secret is in the code, logs or outputs.

## run

```bash
python check_labels.py                 # gold labels vs the guide's mechanical rules -> 0 problems
pytest -q                              # parser + every metric on toy examples (10 tests)
python prompts.py                      # (re)builds ../prompts/*.txt from one instruction block + dev examples
python run.py --split dev --runs 1     # tune on the 20 dev messages (120 calls)
python metrics.py --split dev          # dev scores; v1.0's dev run is kept in ../outputs/archive/dev_v1.0/
python compare_versions.py             # prompt v1.0 vs v1.1 on dev, per model (see ../prompts/VERSIONS.md)
python run.py --estimate               # token + cost budget for the real run, from the dev logs
python run.py --split test --runs 3    # final: 6 prompts x 60 messages x 3 runs = 1,080 calls
python metrics.py --split test         # -> ../outputs/results.csv + ../outputs/metrics/
python figures.py                      # -> ../report/figures/
python errors.py                       # -> ../error_analysis.xlsx
python demo.py --png                   # -> ../demo/ (one message through every prompt)

# extension: same prompts on claude-haiku-5-5, in its own folder (run.py refuses to mix models in one file)
export CLAIMFAST_MODEL=claude-haiku-5-5 CLAIMFAST_OUTPUTS=../outputs/extension_haiku-5-5
python run.py --split test --runs 3 && python metrics.py --split test
```

figures, the error sheet and the demo are built from the main model only (they write to fixed places in the report folder).

`run.py` is resumable: every response is appended to `../outputs/raw/<prompt>/<split>_run<k>.jsonl` as it arrives, so a stop (Ctrl-C, network, a rate limit or an empty credit balance) loses nothing. run the same command again and it continues. it finishes run 1 of every prompt before starting run 2, so a quota stop still leaves a fair one-run comparison.

## files

| file | does |
|---|---|
| `common.py` | schema, data loading, value normalisation (policy, reg, date, amount, booleans, location token-F1) |
| `prompts.py` | the prompt library builder + renderer (examples only ever come from dev) |
| `llm.py` | Anthropic client (official SDK): thinking off, retries, rate-limit/credit stop, token/latency capture |
| `parse.py` | strips `<reasoning>`, extracts the JSON, checks the schema |
| `run.py` | runs prompts x messages x runs, logs raw outputs, tokens, latency, rate-limit headers |
| `metrics.py` | accuracy, macro-F1, confusion, field exact-match/P/R/F1, hallucination, JSON validity, run agreement, cost, injury recall, hard-slice accuracy |
| `errors.py` | the error-analysis sheet (cause + proposed fix per failure) |
| `figures.py`, `demo.py` | report figures, demo page |
| `check_labels.py`, `agreement.py` | gold-label QA, second-person check (Cohen's kappa) |
| `compare_versions.py` | prompt v1.0 vs v1.1 on dev for each model, leaving out each prompt's own few-shot examples |
| `test_metrics.py` | toy-example tests |

## reproducibility

- main model `claude-haiku-4-5` (every response logs the snapshot it resolved to, `claude-haiku-4-5-20251001`), temperature 0, thinking `{"type": "disabled"}`, max tokens 300 (JSON prompts) / 900 (CoT prompts)
- temperature 0 is only accepted on API version `2023-06-01`, so `llm.py` pins that header for this model and sends `temperature` through `extra_body` (the SDK's default version, 2026-10-21, rejects sampling parameters, and Haiku 5.5 rejects any non-default temperature on every version). checked with live calls: temperature 0 returned byte-identical replies to the same prompt 3 times out of 3
- thinking is off so the model has no hidden reasoning step: chain-of-thought only happens when a CoT prompt asks for it, which is what the comparison tests
- extension model `claude-haiku-5-5`: thinking off, effort `medium`, sampling at the API defaults (it can't be set), outputs in `../outputs/extension_haiku-5-5/`. what each model accepts is in `MODELS` in `llm.py`; an unlisted model refuses to start
- exact prompt text hashes, data hashes, model, request settings and price are written to `../outputs/run_config_<split>.json` on every run; every raw response keeps its Anthropic `request_id`
- test set sha256 is in `../data/TEST_LOCK.txt`; prompts were only ever edited against dev
- cost uses Anthropic's list price ($1 / $5 per 1M input / output tokens for Haiku 4.5, $0.10 / $0.50 for Haiku 5.5), override with `CLAIMFAST_PRICE_IN/OUT`
- connections are pinned to IPv4: on a network without an IPv6 route the first call otherwise waited ~75 s and that wait landed in the latency numbers
