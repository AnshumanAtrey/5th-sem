# LLM Mini Project — Case Study 87, Lakshmi Textile Export Compliance Helpdesk (Team 3)

the mini project for LLMs, RAG & Agentic AI, sem 5 (Dr. Dipanjan Biswas). this folder holds the brief, our case
pages and the team's code.

> this is the **mini project** (internal viva 7 Dec 2026, Team 3 at 11:40). the **end-sem project viva** (10 Dec)
> is a different case, #71 Suraksha, in [`../viva-case-study/`](../viva-case-study/).

## the brief

- Dr. Dipanjan's mails of 18–19 Nov: teams of four pick one of the ten mini projects (case studies 81–90), submit
  one per team to the CR's Drive, and every member must be at the viva.
- **Team 3:** Krrish Chavan, Anshuman Atrey, Manas Dange, Ayush Jha.
- our pick: **Case Study 87, Lakshmi Textile Export Compliance Helpdesk**. compare four RAG configurations with
  RAGAS metrics and recommend one on quality and cost.
  - [`Case Study 87 - Lakshmi Textile Export Compliance Helpdesk.pdf`](Case%20Study%2087%20-%20Lakshmi%20Textile%20Export%20Compliance%20Helpdesk.pdf):
    pages 13–14 of the brief, cut page-for-page
  - [`LLM_RAG_Agentic_AI_Mini_projects.pdf`](LLM_RAG_Agentic_AI_Mini_projects.pdf): all ten case studies (20 pages)

| config | chunk / overlap | retrieval | top-k | reranker | generator |
|---|---|---|---|---|---|
| A | 256 / 32 | dense | 4 | no | small |
| B | 512 / 64 | dense | 6 | no | small |
| C | 512 / 64 | dense + reranker | 6 → 3 | yes | small |
| D | 512 / 64 | dense + reranker | 6 → 3 | yes | larger |

## the code — `rag-mini-project/`

this is the team's submission as of 6 Dec 2026 (commit `854faac`), copied in as plain files: no submodule, and
its `.git` was removed.

| brief task | where |
|---|---|
| 1 · corpus + ≥ 40 questions with reference answers | `data/corpus/` (10 SOP-style documents written for the project) · `data/eval_dataset.{json,csv}`: 44 questions = 14 factual, 12 multi-passage, 10 numeric, 8 unanswerable |
| 2 · four configs on the same corpus, differing only in the listed settings | `src/rag_engine.py` (`all-MiniLM-L6-v2` embeddings for all four) |
| 3 · RAGAS-ready table | `outputs/ragas_input_table.{csv,json}`: 176 rows (44 questions × 4 configs) |
| 4 · faithfulness, answer relevancy, context precision, context recall + latency + cost per 100 questions | `outputs/summary_metrics.csv`, `outputs/scored_results_detailed.{csv,json}` |
| 5 · 10 answers where RAGAS and a human disagree | `outputs/manual_audit_10_cases.md` |
| 6 · comparison table, radar / grouped-bar chart, recommendation | `outputs/charts/` · `deliverables/recommendation_memo.md` (picks D) |
| 7 · two further experiments | memo §4: hybrid BM25 + dense with parent-child chunks · a calibrated abstention gate with small → large routing |

also in the folder: `app.py` + `static/index.html` (a FastAPI page that walks through the results) and `VIVA_SCRIPT.md`.

## results as submitted

| config | faithfulness (44) | answer relevancy (36) | context precision (36) | context recall (36) | abstained on unanswerable (8) | mean latency | cost / 100 Qs |
|---|---|---|---|---|---|---|---|
| A | 0.951 | 0.809 | 0.925 | 0.914 | 2 / 8 | 654 ms | $0.0235 |
| B | 0.943 | 0.784 | 0.749 | 0.921 | 2 / 8 | 692 ms | $0.0496 |
| C | 0.947 | 0.801 | 0.963 | 0.917 | 2 / 8 | 760 ms | $0.0503 |
| D | 0.957 | 0.787 | 0.963 | 0.917 | 7 / 8 | 1,889 ms | $0.5526 |

## what is measured and what is simulated

read this before quoting the table above.

- **real:** both chunk settings, MiniLM dense retrieval, the 44 questions and the RAGAS-format table.
- **simulated:** the code never calls an LLM. both "generators" are rules that pick sentences out of the
  retrieved chunks (`_generate_local` in `src/rag_engine.py`). the "reranker" is a keyword-overlap score, not a
  cross-encoder. latency adds a fixed delay per tier, and cost is priced from the token counts of calls that are
  never made.
- **metrics:** computed by a local re-implementation (`src/ragas_evaluator.py`: embeddings + claim splitting),
  not the `ragas` library with an LLM judge. `src/official_ragas_adapter.py` is included but was never run, so
  `outputs/` has no judge-scored results.
- **the abstention gap is written into the code.** the small tier appends an unsupported sentence when a question
  contains "india-uk free trade", "tamil nadu", "jis l 0001" or "pcfc". those are the topics of unanswerable
  questions Q42, Q43, Q38 and Q41. the two tiers also use different hand-set abstention rules. so "D abstains on
  7 of 8, the small configs on 2 of 8" comes from those rules, not from comparing two models.

to turn this into a real comparison:
- replace `_generate_local` with two real models, one small and one larger
- replace the keyword reranker with a cross-encoder
- time the real calls and price them from the API's token counts
- run `official_ragas_adapter.py` with a judge model

## run it

```bash
cd rag-mini-project
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/run_evaluation.py      # rebuilds outputs/ offline (MiniLM downloads once)
.venv/bin/uvicorn app:app --port 8000       # results walkthrough → http://127.0.0.1:8000
```

this hasn't been re-run on this laptop; the numbers above are the outputs committed on 6 Dec.
