# 5-Minute Viva Presentation Script & Examiner Q&A Cheat Sheet

**Project:** Lakshmi Textile Export Compliance Helpdesk — Comparing 4 RAG Configurations with RAGAS Metrics  
**Launch Command:** `uvicorn app:app --host 127.0.0.1 --port 8000` → Open `http://127.0.0.1:8000`

---

## Step-by-Step 5-Minute Live Demo Flow

### Slide 1 — Overview & Controlled Setup (45 sec)
- *"The team had four competing RAG prototypes but only hand-picked demos. I built a controlled benchmark over 10 garment export-compliance SOPs (covering customs documentation, AIR Drawback/RoDTEP, US FTC/CPSIA, EU REACH, UCP 600 LCs, ISPM-15, AQL, and GST LUT) and 44 evaluation questions across four stress-test types: 14 Factual, 12 Multi-Passage, 10 Numeric, and 8 Unanswerable."*
- Point to the 4 Config cards: *"All four share the exact same corpus and `all-MiniLM-L6-v2` embeddings, differing ONLY in chunk size (`256/32` vs `512/64`), top-k (`4`, `6`, `6→3`), reranker, and generator tier."*

### Slide 2 — Live RAG Playground (90 sec — The Showstopper!)
Run **2–3 live presets** in front of the examiner:
1. Click **Q27 (AIR Drawback Calculation)** → Point out how **Config D** actually computes `2.1% × ₹30,00,000 = ₹63,000` vs `2,000 × ₹42 = ₹84,000` → **`₹63,000`**, whereas Configs A, B, and C only quote the raw rate rule without computing the number.
2. Click **Q40 (Brazil MERCOSUR — Unanswerable Trap)** → Point out how **Config D** safely abstains (*"not in Lakshmi knowledge base"*), while **Configs A, B, C** dangerously recite US FTC & UK Brexit labelling laws!
3. *(Optional if examiner asks about chunking)* Click **Q10 (Broken Sewing Needle)** → Expand *"Inspect Retrieved Chunks"* to show how `256/32` (Config A) isolated the Broken Needle section at Rank #1, whereas `512/64` merged it with ISPM-15 Wood Pallets and missed it!

### Slide 3 — RAGAS Metrics & Charts (60 sec)
- Show the **Summary Table**, **Radar Chart**, and **Grouped Bar Chart**.
- Highlight the **3 empirical discoveries**:
  1. **512/64 chunks boost Multi-Passage Recall** (`0.828 → 0.927` from A to B), **but un-reranked top-6 crashes Context Precision** (`0.925 → 0.749`) and doubles input tokens (`2,846`).
  2. **The 6→3 Reranker (C & D) is the biggest retrieval win:** Context Precision jumps **+21.4 points (`0.749 → 0.963`)** while cutting prompt tokens by **46%**.
  3. **Toggle between "Compliance View" and "Raw Unweighted RAGAS"** to explain *why* unanswerable questions must be tracked separately with Abstention Accuracy (`25%` on Small models vs `87.5%` on Larger Config D).

### Slide 4 — Task 5: 10-Case Manual Audit & Limits of RAGAS (60 sec)
- Show **AUDIT-01 & AUDIT-02 (Q27)** and **AUDIT-04 & AUDIT-05 (Q40)**:
  - *"Automated RAGAS gave Config C `Faithfulness = 1.00` on Brazil MERCOSUR even though it gave US law — proving Faithfulness checks grounding in retrieved text, NOT legal correctness."*
  - *"And RAGAS penalized Config D's honest refusal (`AR = 0.20`) below Config C's dangerous bluff (`AR = 0.55`), and penalized Config D's exact arithmetic (`INR 63,000`) because derived numbers aren't verbatim in the SOP."*
- Mention **Judge-Model Dependence** (weak judges miss legal negations/math; frontier judges cost 10–15× more and carry self-preference/verbosity bias).

### Slide 5 — Recommendation Memo & Next 2 Experiments (45 sec)
- *"We recommend **Config D** because **Faithfulness + Safe Abstention** is the decisive metric in export compliance — one customs penalty or LC discrepancy fee (\$75–\$150) exceeds an entire month of Config D's operating cost (\$55/month for 10,000 queries)."*
- Present the **2 Next Experiments** targeting Config D's weakest spots:
  1. **Hybrid BM25 + Dense (RRF) + Section-Aware Parent-Child Chunking (256→512)** to fix narrow-section recall misses like Q10 (`CR 0.917 → ≥ 0.97`).
  2. **Calibrated Reranker-Confidence Abstention Gate + Small→Large Escalation Router** to push Abstention from `87.5% → 100%` (fixing Q39) while cutting blended cost by ~60%.

---

## Anticipated Examiner Questions & Crisp Answers

1. **Q: Why did you not recommend Config C if it is 11× cheaper than Config D?**
   - *A:* Standalone Config C failed 6 out of 8 unanswerable questions (75% wrong-jurisdiction bluff rate) and failed to execute numeric Drawback/RoDTEP calculations. In export compliance, a single wrong-jurisdiction citation or Section 114AA penalty vastly outweighs saving ₹0.43 per query. However, in Experiment 2 we explicitly propose using Config C as a fast tier behind a confidence router!
2. **Q: Explain each of the 4 RAGAS metrics in one sentence.**
   - *A:* **Faithfulness** = fraction of generated answer claims entailed by retrieved contexts (hallucination check). **Answer Relevancy** = how directly the answer addresses the user's question without off-topic filler. **Context Precision** = rank-weighted precision (MAP@K) measuring whether relevant chunks appear at the top of retrieved results. **Context Recall** = fraction of reference-answer facts covered by the retrieved chunks.
3. **Q: How can a system get Faithfulness = 1.00 and still give a totally wrong answer?**
   - *A:* Faithfulness only measures consistency between the *answer* and the *retrieved context*. In AUDIT-04 (Q40, Brazil MERCOSUR) and AUDIT-08 (Q10, Broken Needle), retrieval fetched wrong/unrelated SOP chunks, and the generator faithfully quoted them — yielding `Faithfulness = 1.00` despite 0% real-world usefulness.
4. **Q: Why did Config A beat Configs B, C, and D on Q10 (Broken Needle Policy)?**
   - *A:* In `DOC-08`, the 256-token chunker isolated Section 5 (Broken Needle Policy) into its own chunk so its embedding stayed focused. The 512-token chunker merged it with Wood Pallets (ISPM-15) and Carton Marks, diluting the mean-pooled dense vector so top-6 dense retrieval missed it — and a reranker cannot recover a chunk that initial retrieval never fetched!
5. **Q: What happens if you swap the RAGAS judge model from GPT-4o-mini to GPT-4o?**
   - *A:* Stronger judges reduce JSON formatting failures and better catch subtle legal negations (like RoSCTL vs RoDTEP incompatibility), raising human-judge alignment, but increase eval cost ~10–15× and introduce *self-preference bias* if the same model family also powers Config D.
