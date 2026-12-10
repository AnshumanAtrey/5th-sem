# Suraksha Digital Payments Fraud Desk: TF-IDF + LR vs LLM, tested on real SMS

Case Study 71, LLMs, RAG & Agentic AI (viva, 10 Dec 2026) · Anshuman Atrey · 150096724029 · B.Tech CSE 2024–28

The case gives two tables and asks whether a one-day TF-IDF + logistic regression baseline or a few-shot LLM
should classify 2 million reported SMS a month into **Phishing / Legitimate / Promotional**. This project answers
the five tasks from the case's own numbers, and then **runs the experiment for real** on public SMS data with two
Claude models, to check whether the case's conclusions hold.

- Paper answers (Tasks 91.1–91.5): [`docs/case-answers.md`](docs/case-answers.md)
- What to say in the viva: [`docs/VIVA.md`](docs/VIVA.md)
- Script to speak over the website, section by section: [`docs/SCRIPT.md`](docs/SCRIPT.md)
- One-page model-selection recommendation: [`docs/recommendation.md`](docs/recommendation.md)
- Interactive website for the viva (cascade lab, retrain lab, live baseline scorer): `cd web && bun run build && bun run start`,
  then open http://localhost:3000. Details under [Website](#website).

## Results

Run on 10 Dec 2026: 5,128 API calls with 0 errors and 0 refusals, **$3.07 total** (₹285). Every answer, with its
token counts and request id, is in `results/llm_raw/`.

**1. Old SMS (1,165 test messages), the case's Table 91.1 setting**

| Model | Phishing P | Phishing R | Phishing F1 | Macro-F1 |
|---|---|---|---|---|
| TF-IDF + LR | **0.927** | 0.817 | 0.868 | 0.816 |
| Haiku 5.5 zero-shot | 0.681 | 0.899 | 0.775 | 0.825 |
| Haiku 5.5 few-shot | 0.763 | 0.917 | 0.833 | 0.867 |
| Opus 5.5 zero-shot | 0.829 | **0.936** | 0.879 | **0.902** |
| Opus 5.5 few-shot | 0.853 | 0.908 | **0.880** | 0.895 |

- On familiar data the baseline is competitive. It has the best phishing precision, and its phishing F1 beats
  both Haiku runs.
- Haiku's extra macro-F1 comes from the Promotional class (0.785 vs 0.609 F1).
- Haiku flags odd personal chats ("I got your back! Do you have any dislikes in bed?") as scams: 24 false alarms
  zero-shot.
- Opus is best overall.
- Few-shot did not help Opus (0.895 vs 0.902), probably because the examples carry the dataset's own noisy
  spam/smishing split.

**2. New 2026 Indian scams (91 scams + 26 normal Hinglish chats), the case's Task 91.4 setting**

| Model | Scams caught | Hinglish (29) | ScamShield-IN (62) | False alarms on normal Hinglish |
|---|---|---|---|---|
| TF-IDF + LR | **21%** | 28% | 18% | 0 of 26 |
| Haiku 5.5 zero-shot | 99% | 97% | 100% | 0 of 26 |
| Haiku 5.5 few-shot | 100% | 100% | 100% | 0 of 26 |
| Opus 5.5 zero / few-shot | 100% | 100% | 100% | 0 of 26 |

The case reported a fall to 0.55. On our data the fall is worse, to 0.21. The baseline's top phishing words are
old-style ("call, claim, customer, prize, http") and the new scams use KYC, UPI, OTP and Hinglish.

**3. Cost and speed (Table 91.2 with measured numbers)**

| Option | ₹ per million | ₹ per month (2 M) | p95 latency | New scams caught |
|---|---|---|---|---|
| TF-IDF + LR | 150 (case) · 201 CPU-s measured | 300 | 0.2 ms | 21% |
| Haiku 5.5 few-shot | 3,783 | 7,567 | 1.7 s | 100% |
| Opus 5.5 few-shot | 1,14,490 | 2,28,980 | 1.8 s | 100% |
| *case's LLM* | *46,000* | *92,000* | *1.4 s* | *89%* |

The case's ₹46,000 per million falls between the small and the large model. The model choice moves the bill
30×, more than the baseline-vs-LLM choice does on the case's own numbers.

**4. The case's cascade has a blind spot (Task 91.4b)**

| Cascade, Haiku few-shot | Share sent to LLM | Old-SMS macro-F1 | New scams caught | ₹ per month |
|---|---|---|---|---|
| case's band 0.2–0.8 | 8.8% | 0.852 | **57%** | 969 |
| 0.1–0.8 | 12.6% | 0.868 | 85% | 1,255 |
| **0.05–0.8** | 19.6% | **0.884** | **97%** | **1,781** |
| 0.02–0.8 | 52.2% | 0.874 | 100% | 4,249 |

- The baseline is *confidently wrong* on new scams: 39 of the 91 score below 0.2 phishing probability. The
  case's band never sends them to the LLM.
- Widening the lower edge to 0.05 catches 97% of new scams.
- The cost is ₹1,781 a month: 4% of Haiku alone and under 1% of Opus alone.
- Old-SMS macro-F1 also rises, to 0.884.
- The same cascade with Opus costs ₹45,113 and catches the same 97%.
- Cost is priced at the share routed on old-style traffic. The share on new scams is higher (80%), so the bill
  grows as long as a new pattern is live. The weekly retrain is what brings it back down.

**5. Weekly retrain on LLM labels (Task 91.4c)**: mean of 5 random week-1/week-2 splits of the new-scam set,
teacher = Haiku few-shot.

| Retrain | New scams caught in week 2 (weight 1) | (weight 10) | Old-SMS macro-F1 |
|---|---|---|---|
| before retrain | 19% | 19% | 0.816 |
| LLM labels as given | 57% | **87%** | 0.813–0.815 |
| 25% of LLM phishing labels wrong | 38% | 65% | 0.810–0.814 |
| 50% wrong | 25% | 40% | 0.810–0.812 |

- Retraining works, but only if the ~58 new examples are weighted up against 4,660 old ones (weight 10).
- Wrong teacher labels erase the gain almost one for one. This is the case's risk, measured.
- Old-SMS accuracy does not drop, so a regression test on old data would *not* catch a bad teacher.
- A human-checked sample of the new labels is needed.

**6. Could a better baseline have changed it?** Eleven setups, all fitted on the training SMS only
(`ours_baseline_alternatives`). Balanced class weights, chosen by 5-fold cross-validation on the training data, lift
old-SMS macro-F1 from 0.816 to 0.870 and catch 49 of 91 new scams alone instead of 19 (3 of 26 normal chats flagged).
Link, number and money flags reach 62, naive Bayes 70 with 7 false alarms. Character n-grams do not help (19). None
comes near the LLMs' 99–100%, so the recommendation holds.

Charts: `results/figures/`. Full tables: `results/tables/`. Message-level side-by-side files:
`results/tables/side_by_side_{test,new_scam}.csv`.

## Data

| Set | Source | Messages | What it stands for |
|---|---|---|---|
| train / test (80/20, stratified) | [Mendeley SMS Phishing Dataset](https://data.mendeley.com/datasets/f45bkkt8pr), Mishra & Soni 2022, CC BY 4.0 | 4,660 / 1,165 | the case's labelled history and its test set |
| new_scam | [ScamShield-IN](https://huggingface.co/datasets/haxrits/ScamShield-IN) (Jun 2026, India-specific fraud types) + [Hinglish scam set](https://huggingface.co/datasets/bolewara/hinglish-scam-text-dataset) (Aug 2026, hand-written) | 91 scams + 26 normal Hinglish | the case's "new Hinglish KYC scam that appeared last month" |

Label mapping: Mendeley `smishing → phishing`, `spam → promotional`, `ham → legitimate`. From ScamShield-IN only
the India-specific fraud types are used (KYC, OTP, UPI, fake police/court notice, loan, lottery, job, insurance,
investment); its "Generic Promo Fraud" rows are old-style prize texts and are left out. Exact duplicates are
removed, and `tests/test_data_integrity.py` checks that no message appears in two sets.

**Honest limits of the data.**
- The Mendeley messages are older UK-era SMS (a partial clone of the UCI SMS Spam Collection), and its
  "legitimate" class is mostly personal chat, not bank alerts.
- Its spam/smishing split is noisy: prize texts appear under both labels.
- The new-scam messages are recent and Indian but written by the dataset authors, not collected from real
  inboxes, and there are only 117 of them.
- So our numbers are a proxy that tests the case's *claims*. They do not reproduce its exact figures.
- No public dataset that is recent, real, Indian and three-class exists: banks and telecoms do not publish
  customers' SMS.

## Method

| Step | Module | What it does |
|---|---|---|
| 0 | `src/case_paper/answers.py` | Tasks 91.2, 91.3, 91.4b from the case tables |
| 1 | `src/data/sources.py` | downloads the three datasets (curl_cffi, because Mendeley's file host sits behind a Cloudflare check) |
| 2 | `src/data/prepare.py` | cleans, maps labels, dedupes, splits, builds the new-scam set |
| 3 | `src/baseline/tfidf_lr.py` | TF-IDF (word 1–2 grams, sublinear tf) + logistic regression, library defaults, no tuning on test |
| 4 | `src/llm/` | Claude Haiku 5.5 and Claude Opus 5.5, zero-shot and few-shot (4 examples per class from train), JSON-schema answer `{label, reason}`, adaptive thinking at low effort, system prompt cached |
| 5 | `src/evaluation/` | per-class P/R/F1, macro-F1, recall on new scams, real ₹ per million from token counts, p95 latency |
| 6 | `src/cascade/router.py`, `src/baseline/alternatives.py` | the case's cascade (baseline first, LLM for phishing probability inside a band), a band sweep, and 11 other baseline setups tried alone and inside the case's band |
| 7 | `src/retrain/weekly.py` | weekly retrain on LLM labels, with deliberately wrong labels to show the risk |
| 8 | `src/viz/figures.py` | report charts (PNG) |

The SMS text is fenced in `<sms>` tags and the prompt says to classify it, never to follow it. That is the
prompt-injection guardrail from Unit 5 of the syllabus: a scam SMS can carry instructions aimed at the model.

Costs: Anthropic list prices (Haiku 5.5 $0.10 / $0.50, Opus 5.5 $4 / $20 per million input / output tokens,
cache reads $0.01 / $0.20), converted at ₹92.64 per USD (10 Dec 2026). The baseline uses the case's ₹150 per
million figure. Our own measured CPU time is reported next to it.

## Project layout

```
config/settings.py        every setting: paths, labels, models, prices, business numbers
src/
  data/                   sources.py (download) · prepare.py (clean, map, split)
  baseline/tfidf_lr.py    train, predict, top words, per-message latency
  llm/                    client.py (API call) · prompts.py · runner.py (parallel, cached, resumable)
  evaluation/             metrics.py · costs.py · compare.py (side-by-side tables)
  case_paper/answers.py   the case's own maths
  cascade/router.py       cheap-first routing
  retrain/weekly.py       retrain-on-LLM-labels experiment
  viz/figures.py          charts
  web/export.py           results as JSON for the website
  io_utils.py             saves every table as CSV + Markdown
pipeline/step0…step9      one small script per step, each calls into src/
tests/                    case maths, metrics, router, data leakage, website parity
data/processed/           train.csv · test.csv · new_scam.csv   (data/raw/ is re-downloaded)
results/
  llm_raw/                every LLM answer with tokens, latency, request id (JSONL, resumable)
  predictions/            baseline predictions with class probabilities
  tables/                 all result tables (.csv + .md) and side-by-side message files
  figures/                report charts (PNG)
docs/                     case answers, recommendation, viva notes and script
web/                      the website: Next.js app (src/app, src/components/landing, src/lib) + public/data/
```

## Run it

```bash
cd suraksha-fraud-desk
python3.12 -m pip install -r requirements.txt
cp .env.example .env            # then put your ANTHROPIC_API_KEY in .env (git-ignored)
python3.12 run_all.py --skip-llm   # everything except the paid API step, using the cached answers
python3.12 run_all.py              # full run; the API step only pays for answers not cached yet
python3.12 -m pytest -q            # tests
python3.12 -m pipeline.step4_llm --models claude-haiku-5-5 --limit 10   # a small paid pilot
```

## Website

```bash
cd web
bun install                      # once
bun run build && bun run start   # then open http://localhost:3000   (bun run dev for live editing)
bun run test                     # the site's JavaScript against sklearn and the Python cascade (pytest runs it too)
python3.12 -m pipeline.step9_web_data   # from the project folder: rebuild web/public/data/ after a new run
```

A Next.js 16 app with a static export (`out/`): Tailwind 4, shadcn/Radix components, Recharts, Phosphor icons and
Motion. `src/app/page.tsx` is the landing page, `src/app/explorer/` the message explorer. Each section is its own
component in `src/components/landing/`. `src/lib/data.ts` reads `public/data/*.json` at build time and derives every
number in the copy; `src/lib/ml/` holds the TF-IDF + LR scorer, the metrics and the cascade, ported from Python and
checked by `tests/parity.test.mjs`. It never calls the API: every Claude answer on the page is a recorded one, and no
key goes near the browser.

The page is organised by the case paper: each task (91.1 to 91.5) is a section, each question is its heading word for
word with our answer next to it, and the evidence sits in collapsible panels under it. The panels hold: a step-by-step
trace of one SMS through the baseline (tokens, dictionary columns, TF, IDF, the sparse matrix row, the scores, softmax,
the cascade, and how training would move the weights), the training loop and every model setting, results and
confusion matrices whose cells open the explorer, measured bills and the options as plans, cost against recall, the
cascade lab (drag the band over every real message), the band sweep, the retrain loop and lab, and the baseline
alternatives. A link to any panel opens it, e.g. `/#inside`, `/#lab`.

## Papers this project leans on

- Is Escalation Worth It? On the Depth of LLM Cascades. arXiv 2605.06350, May 2026. Cheap-first cascades and
  when escalating to a bigger model pays.
- Chen, Zaharia, Zou. FrugalGPT. arXiv 2305.05176, TMLR 2024. The original LLM cascade for cost.
- SMS phishing (smishing) detection: a systematic review. arXiv 2604.11429, Apr 2026. Reports US$470 M of US
  smishing losses in 2024.
- Johnny Still Receives Spam SMS. arXiv 2609.01171, Sep 2026. Current spam filters still miss evolving SMS
  campaigns.
- SpaLLM-Guard: LLMs for SMS spam detection. arXiv 2501.04985. Zero-shot, few-shot and fine-tuned LLMs vs
  classical models.
- Mishra & Soni (2022), SMS Phishing Dataset for Machine Learning and Pattern Recognition, Mendeley Data,
  https://data.mendeley.com/datasets/f45bkkt8pr.

## What we did not do

- No fine-tuning of the LLM, because the case asks about prompting.
- No RAG over a scam knowledge base. That is the natural next step: retrieve the latest RBI/CERT-In scam
  advisories into the prompt so the LLM sees this month's pattern by name.
- No live LLM calls from the website. It replays the recorded answers, so the numbers on it are the measured ones.
