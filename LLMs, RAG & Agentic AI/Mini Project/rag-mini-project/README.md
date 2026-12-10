# Lakshmi Textile Export Compliance Helpdesk — RAGAS Evaluation Demo

**Course Outcome:** CO3 | **Topic:** Evaluating and Comparing RAG Configurations with RAGAS Metrics  

An end-to-end, viva-ready evaluation suite and interactive web demo objectively comparing four candidate RAG configurations (**A, B, C, D**) over a shared 10-document garment export-compliance corpus and a 44-question benchmark (Factual, Multi-Passage, Numeric, and Unanswerable).

---

## Quick Start (Run Viva Demo in 1 Command)

All evaluation outputs and charts are already generated in `outputs/`. To launch the interactive Viva Presentation Web App:

```bash
uvicorn app:app --host 127.0.0.1 --port 8000
```

Then open **http://127.0.0.1:8000** in your browser.  
*(Use Left/Right arrow keys `←` / `→` or the top tabs to step through all 6 presentation sections live!)*

To re-run the entire 44-question × 4-config evaluation pipeline and regenerate all CSVs, JSONs, and Matplotlib charts from scratch (runs 100% locally offline in ~15 seconds):

```bash
python3 src/run_evaluation.py
```

*(Optional)* To run the official LLM-judged `ragas` library against our exported `outputs/ragas_input_table.json` using an OpenAI API key:

```bash
export OPENAI_API_KEY="sk-..."
python3 src/official_ragas_adapter.py --config D --judge gpt-4o-mini
```

---

## Candidate Configurations (Controlled Experiment)

All four pipelines share the exact same 10 export-compliance SOPs (`data/corpus/`) and the same dense embedding model (`sentence-transformers/all-MiniLM-L6-v2`), differing **only** in the four required axes:

| Config | Chunk Size / Overlap | Retrieval | Top-k | Reranker | Generator Tier |
|---|---|---|---|---|---|
| **A** | `256 / 32` | Dense | `4` | No | Small model |
| **B** | `512 / 64` | Dense | `6` | No | Small model |
| **C** | `512 / 64` | Dense + Reranker | `6 → 3` | Yes | Small model |
| **D ★** | `512 / 64` | Dense + Reranker | `6 → 3` | Yes | Larger model |

---

## Key Results Summary

| Config | Faithfulness (All 44) | Answer Rel. (36 Ans.) | Context Prec. (36 Ans.) | Context Rec. (36 Ans.) | Abstention Acc. (8 Unans.) | Avg Latency | Cost / 100 Qs |
|---|---|---|---|---|---|---|---|
| **A** | 0.951 | 0.809 | 0.925 | 0.914 | 25.0% (2/8) | 654 ms | \$0.0235 (₹2.03) |
| **B** | 0.943 | 0.784 | 0.749 | 0.921 | 25.0% (2/8) | 692 ms | \$0.0496 (₹4.29) |
| **C** | 0.947 | 0.801 | **0.963** | 0.917 | 25.0% (2/8) | 760 ms | \$0.0503 (₹4.35) |
| **D ★** | **0.957** | 0.787* | **0.963** | 0.917 | **87.5% (7/8)** | 1,889 ms | \$0.5526 (₹47.80) |

- **Recommendation:** **Config D** — highest Faithfulness (**0.957**) and Safe Abstention (**87.5%** vs 25% for small models), top Context Precision (**0.963**), and the only configuration executing derived Drawback/RoDTEP arithmetic accurately, at just ₹0.48/query (₹4,780/month for 10,000 queries — cheaper than a single LC discrepancy fee).

---

## Project Structure & Deliverables

- `data/corpus/` — 10 domain-realistic export compliance SOPs (Documentation, Duty Drawback/RoDTEP, US FTC/CPSIA, EU/UK REACH & DPP, Buyer Audits OEKO-TEX/GOTS/SA8000, Rules of Origin/REX/FTAs, UCP 600 LCs, Packaging/ISPM-15/Needle Detection, AQL/Lab Testing, GST LUT/IGST & Penalties).
- `data/eval_dataset.json` & `data/eval_dataset.csv` — **Deliverable 1:** 44 evaluation questions (14 Factual, 12 Multi-Passage, 10 Numeric, 8 Unanswerable) with reference answers.
- `outputs/ragas_input_table.csv` & `.json` — 176-row RAGAS `SingleTurnSample` table (`user_input`, `retrieved_contexts`, `response`, `reference`).
- `outputs/scored_results_detailed.csv` & `outputs/summary_metrics.csv` — **Deliverable 2:** Scored results table across all 4 configurations.
- `outputs/charts/` — **Deliverable 2 (Charts):** `radar_comparison.png`, `grouped_bar_comparison.png`, `cost_quality_tradeoff.png`, `category_breakdown.png`.
- `outputs/manual_audit_10_cases.md` & `.json` — **Task 5:** 10 manually reviewed RAGAS vs Human disagreements + judge-model limitations.
- `deliverables/recommendation_memo.md` — **Deliverable 3:** One-page executive Recommendation Memo with two proposed next experiments.
- `app.py` + `static/index.html` — Interactive Viva Presentation Web App with live A/B/C/D side-by-side playground.
- `VIVA_SCRIPT.md` — 5-minute viva presentation guide & examiner Q&A cheat sheet.
