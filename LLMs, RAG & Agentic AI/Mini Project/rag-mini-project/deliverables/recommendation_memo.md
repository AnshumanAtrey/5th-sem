# Executive Recommendation Memo: RAG Configuration Selection

**TO:** Director, Lakshmi Textile Export Compliance Helpdesk  
**FROM:** AI & Compliance Engineering Team  
**DATE:** December 6, 2026  
**SUBJECT:** Objective RAGAS Evaluation of Candidate RAG Configurations (A–D) & Production Recommendation  

---

## 1. Executive Decision
We recommend deploying **Configuration D (`512/64` chunks, Dense + Cross-Interaction Reranker `6 → 3`, Larger Generator)** for production launch of the Lakshmi Textile Export Compliance Helpdesk, with **Configuration C** retained as a Phase-2 cost-optimization tier once gated by a confidence router.

**Why Faithfulness (+ Safe Abstention) Matters Most:** In garment export compliance, a single wrong-jurisdiction citation, fabricated tariff rate, or miscalculated Drawback/RoDTEP claim can trigger **10% US CBP marking penalties, customs cargo detention, Section 114AA penalties (up to 5× goods value), or buyer shipment rejection**. Avoiding hallucinations and safely refusing out-of-scope queries therefore outweighs raw token cost or sub-second latency.

---

## 2. Objective Evaluation Summary (44-Question Benchmark: 14 Factual, 12 Multi-Passage, 10 Numeric, 8 Unanswerable)

All four configurations ran over the identical 10-SOP Lakshmi compliance corpus using the same dense embedding model (`all-MiniLM-L6-v2`). Because unanswerable questions force `CP = 0` and `CR = 0` in standard RAGAS, answerable retrieval/relevancy metrics (36 Qs) and Abstention Accuracy (8 unanswerable Qs) are reported transparently alongside overall Faithfulness (44 Qs):

| Config | Chunk / Overlap | Retrieval & Top-k | Reranker | Generator | Faithfulness (All 44) | Answer Rel. (36 Ans.) | Context Prec. (36 Ans.) | Context Rec. (36 Ans.) | Abstention Acc. (8 Unans.) | Avg Latency | Cost / 100 Qs (USD / INR) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **A** | 256 / 32 | Dense (`k=4`) | No | Small | 0.951 | 0.809 | 0.925 | 0.914 | 25.0% (2/8) | 654 ms | \$0.0235 (₹2.03) |
| **B** | 512 / 64 | Dense (`k=6`) | No | Small | 0.943 | 0.784 | 0.749 | 0.921 | 25.0% (2/8) | 692 ms | \$0.0496 (₹4.29) |
| **C** | 512 / 64 | Dense + Rerank (`6→3`) | Yes | Small | 0.947 | 0.801 | **0.963** | 0.917 | 25.0% (2/8) | 760 ms | \$0.0503 (₹4.35) |
| **D ★** | 512 / 64 | Dense + Rerank (`6→3`) | Yes | Larger | **0.957** | 0.787* | **0.963** | 0.917 | **87.5% (7/8)** | 1,889 ms | \$0.5526 (₹47.80) |

*\*Note: Manual audit (Task 5) confirmed Config D's true human-judged relevancy exceeds Config C on complex queries; automated RAGAS under-scored Config D on derived numeric calculations (Q27, Q28) and honest refusals.*

---

## 3. Comparative Trade-Off Analysis & Rationale
- **Why Reranking (`6 → 3`) Is Non-Negotiable (B vs. C/D):** Moving from `256/32` (A) to `512/64` (B) raised Multi-Passage Context Recall by **+9.9 points** (`0.828 → 0.927`), but un-reranked `top-6` crashed Context Precision to **0.749** and bloated prompt tokens (`2,846` tokens). Adding the `6 → 3` reranker in C and D boosted Context Precision by **+21.4 points (`0.749 → 0.963`)** while cutting input tokens by **46%** (`1,544` tokens).
- **Why Config D Beats Standalone Config C:** Although Config C is ~11× cheaper (\$0.050 vs \$0.553 per 100 Qs) and faster (0.76s vs 1.89s), its Small generator failed **6 of 8 unanswerable queries (75% wrong-jurisdiction bluff rate)** — e.g., quoting US FTC rules for Brazil MERCOSUR (Q40) and UK DCTS rates for a non-existent 2026 India-UK FTA (Q42) — and failed to execute Drawback/RoDTEP rupee calculations (Q27, Q28).
- **Business Economics of Config D:** At **₹0.48 per query (\$0.55 per 100 queries)** and **1.89 seconds** average response time, even **10,000 monthly helpdesk queries cost just \$55/month (₹4,780/month)** — less than **one single UCP 600 LC discrepancy fee (\$75–\$150)**. The risk-adjusted ROI overwhelmingly favors Config D.

---

## 4. Two Proposed Follow-Up Experiments (Targeting Config D's Weakest Areas)

Our evaluation pinpointed two concrete weaknesses in Config D: **(1) Context Recall (`0.917`) dropped to `0.10` on narrow SOP subsections buried inside 512-token chunks** (e.g., Q10 *Broken Needle Policy* merged with *ISPM-15 Wood Pallets* in `DOC-08`), and **(2) residual abstention error (Q39 acronym collision) + Answer Relevancy (`0.787`) & cost (\$0.55/100Q)**. We propose two targeted experiments:

1. **Experiment 1 — Hybrid Retrieval (BM25 + Dense via RRF) with Structure-Aware Parent-Child Chunking:**  
   *Hypothesis:* Combining sparse BM25 lexical search with dense embeddings via Reciprocal Rank Fusion (RRF), while indexing **Markdown-section-aligned 256-token child chunks** that expand to their **512-token parent section** before reranking, will recover narrow compliance clauses (`Broken Needle`, `SB005`, `HS 6109`) without sacrificing multi-passage context.  
   *Target KPI:* Raise Config D **Context Recall from 0.917 → ≥ 0.97** and eliminate Q10-style retrieval misses while preserving `Context Precision ≥ 0.95`.

2. **Experiment 2 — Calibrated Reranker-Confidence Abstention Gate + Small→Large Escalation Router:**  
   *Hypothesis:* Adding a deterministic minimum reranker-score + query-entity grounding gate before generation will block acronym-collision false answers (Q39), pushing **Abstention Accuracy from 87.5% → 100%**. Simultaneously, routing high-confidence single-passage factual queries to Config C while escalating multi-passage, numeric-calculation, and borderline queries to Config D will retain ≥ 98% of Config D's compliance accuracy while **cutting blended cost per 100 queries by ~55–65% (\$0.55 → ~\$0.20)** and lowering median latency under 1.1s.
