<style>body{font-size:9.3pt} table{font-size:8.2pt} h2{margin-top:10px}</style>

# PolicyLens · ingestion pipeline for regulatory circulars + policy PDFs

Anshuman Atrey · 150096724029 · B.Tech CSE (Elon Musk 2024) · LLMs, RAG & Agentic AI · Assignment_1_2, case study 2 · Nov 2026

## 1. the problem

a lending company's compliance analyst asks "what's the cash disbursement cap on gold loans?" → today that's searching folders by file name and re-reading pages for an hour, and keyword search misses answers worded differently from the question. what management wants is a retrieval layer that returns the right passage **with its document, page and section** in seconds. this case study is the half that decides whether that can work at all: getting 300+ messy PDFs into a vector index correctly. answer generation is out of scope.

## 2. architecture

<img src="architecture.svg" style="width:100%">

<p class="caption">every stage is its own module in <code>src/</code> (parse, clean, chunk, enrich, embed, index), <code>ingest.py</code> runs them and does stage 7. one collection per chunking strategy, everything else identical.</p>

## 3. corpus

35 public PDFs, **827 pages**, 20.5 MB, 2005 → Oct 2026, all from regulators, government gazettes or policies that lenders publish on their own sites (manifest: title, issuer, date, url, page count, text type, tables, layout, supersedes, sha256).

| mix | target in the brief | this corpus |
|---|---|---|
| text-native | ~60% | 27 docs (77%) |
| scanned → OCR | ~20% | 7 docs + 1 with a broken text layer (23%) · 37 pages |
| important tables | ~20% | 11 docs (31%): LTV, risk weights, provisioning, penalty schedule, charges |
| longer than 50 pages | ≥ 3 | 4 (KYC 2016: 107, NBFC KYC 2025: 96, capital adequacy: 58, credit facilities: 54) |
| two-column | ≥ 2 | 3 (RBI Bulletin article, a bilingual Gazette scan, FIU-IND brochure) |

issuers: RBI 16 · Ministry of Finance gazette notifications 8 · Muthoot 3 · Shriram 2 · Bajaj Housing Finance · CBDT · Income Tax Dept · MeitY · Ministry of Law · FIU-IND. two real version pairs are in it on purpose: the 2025 NBFC KYC Directions supersede the 2016 KYC Master Direction, and the Nov 2025 credit-facilities Directions supersede the June 2025 gold/silver lending Directions → that's what the version logic gets tested on.

the PDFs aren't in the ZIP (size). `src/fetch_corpus.py` re-downloads every one and checks it against the manifest's sha256. that took real work: rbidocs answers plain Python with an HTML challenge page, egazette has a broken certificate chain, and incometaxindia fingerprints the TLS handshake (403 even for curl) → curl with browser headers, and a Chrome-impersonating fallback (curl_cffi) for the last one. all 35 re-download byte-identical.

## 4. design decisions

| stage | choice | why | how I checked it |
|---|---|---|---|
| parse | **PyMuPDF**: text blocks with font size / weight, `find_tables` → markdown, two-column reading order (left column then right, inside bands between full-width blocks) | fast (C), gives bounding boxes + fonts for headings and columns, has a table finder; pdfplumber is ~10× slower, unstructured is heavy | 10 random pages read against their page images (§6.3) |
| scanned pages | < 60 chars of text (or a page-sized image with < 400 chars) → **Tesseract 300 dpi, `eng+hin`**; mean word confidence < 60 is logged | free, local. `eng` alone turned the bilingual Gazette's Hindi pages into junk (confidence 32–39); `eng+hin` reads them at 85–91 and is also better on the English pages | hand-transcribed 2 real scans → word accuracy (§6.3) |
| broken text layers | if > 12% of a page's words flip case mid-word (`rfarTjf`, `cJA`), the text layer is junk (a legacy Hindi font mapped to Latin) → OCR that page instead | one document had a hidden OCR layer like this; every legit page in the corpus scores ≤ 0.05, the junk pages 0.24–0.25 | measured on all 738 text pages before choosing 0.12 |
| clean | a line in the top / bottom 9% of the page that repeats on ≥ 40% of the document's pages = running header/footer; page numbers; soft hyphens + broken hyphenation; NFKC; wrapped lines joined; **blocks that are > 50% Devanagari kept out** | removal is restricted to the page edges, so body text can't be deleted by accident. the Hindi blocks are the Gazette's Hindi twin of the English text, and the English-only embedder can't represent them | every removed line is counted per document in the log; before/after for one page in §6.3 |
| chunk | **fixed**: 500-token windows, 100 overlap · **structure**: new section at every heading or numbered clause (`4.`, `5.1`, `Chapter III`, `Annex`), packed to 300–800 tokens, a table never split mid-row (a big table is split by rows with its header repeated) | fixed = the standard baseline; structure = how circulars are actually written (one clause = one rule) | both strategies, same everything else (§6.1) |
| enrich | doc_id, title, issuer, issue_date, url, page_start/end, section_title, source_hash, supersedes, is_current, superseded_by, has_table, ocr, chunk_strategy, chunk_index, n_tokens, ingested_at, pipeline_version | **filter**: issuer, date, is_current, has_table, doc_id · **cite**: title + page range + section + url · **versions**: source_hash, supersedes, is_current, pipeline_version | sample records in `evidence/` |
| embed | **nomic-embed-text-v1.5** (quantised ONNX via fastembed), 768-d, L2-normalised, `search_document:` / `search_query:` prefixes, 16 chunks per call with retry + back-off, 1 sequence per forward pass | 8192-token window, so an 800-token chunk is never cut (the class's all-MiniLM-L6-v2 truncates at 256 tokens → it would only see the first third of every chunk). runs on CPU, no key, $0 | batch 16 per forward pass hit 5.6 GB and pushed this 8 GB laptop into swap; 1 per pass = 0.8 GB and faster (no padding) |
| index | **Qdrant** local mode, cosine, deterministic point ids `uuid5(collection, doc, chunk, file hash)` | embedded = nothing to run or pay for; the same code on a Qdrant server gets HNSW (m 16, ef_construct 100) | collection counts + duplicate check after every run |
| operate | sha256 per file + pipeline version: unchanged → skip · changed file or upgraded pipeline → delete the doc's old chunks, add the new · `supersedes` → old version `is_current=false` (search hides it) · `--prune` → withdrawn files deleted · per-file errors logged, never fatal | the whole point of "idempotent": a nightly re-run of 300 PDFs should only touch what changed | run 2 logs (§6.4) |

## 5. evaluation setup

25 questions a compliance analyst would actually ask, written from reading the documents **before** any tuning: 15 direct, 5 that need a value from a table, 5 worded far away from the source ("before we brand a borrower a cheat in our records, how long must we give them to tell their side?" → the source says "a reasonable time of not less than 21 days to the Person"). 4 have their answer on a scanned page, 3 on a two-column page, 23 different documents. every gold = document + physical page(s) + a verbatim snippet, and I re-checked all 25 snippets on their gold page (21 in the text layer, 4 through OCR).

hit = a retrieved chunk from the gold document whose page range overlaps a gold page · Recall@3/5/10 · MRR@10 · both strategies get the identical parser, cleaner, embedder and index, only the chunker differs · search runs with the production default (superseded versions hidden).

## 6. results

### 6.1 chunking: structure-aware vs fixed (dense retrieval, everything else identical)

| questions | strategy | Recall@3 | Recall@5 | Recall@10 | MRR@10 |
|---|---|---|---|---|---|
| original 25 | structure-aware | 0.56 | **0.76** | 0.84 | **0.575** |
| original 25 | fixed 500 / 100 | **0.60** | 0.60 | 0.84 | 0.480 |
| held-out 10 | structure-aware | 0.50 | 0.70 | 0.80 | 0.483 |
| held-out 10 | fixed 500 / 100 | 0.50 | 0.70 | **0.90** | **0.523** |

<p class="caption">takeaway: structure-aware puts the gold passage higher on the original set, the held-out set is a tie. with 25 + 10 questions one question moves recall by 4 / 10 points → "slightly better, not proven".</p>

**which won, and why I think so** → structure-aware, narrowly. one clause = one chunk, so a rule and its own context are embedded together; that shows on the paraphrased questions (R@5 0.80 vs 0.40) where the wording gives nothing away. fixed windows cut clauses in half, but the 100-token overlap gives every passage a second chance → fixed catches up at R@10. structure-aware also makes 18% fewer chunks (715 vs 877) and embeds 19% fewer tokens, and its citations read like the document ("A. Risk Weight Assets › 18. ...") instead of starting mid-sentence. so it's the default, but its retrieval edge on its own is within noise.

**3 questions where the strategies disagree** (dense; all 8 are in `eval/disagreements.md`):

| question | structure | fixed | why |
|---|---|---|---|
| Q03 · table: risk weight on consumer credit (personal loans) | **1** | 3 | the structure chunk is one row group of the risk-weight table with its header; the fixed window mixes the table's tail with the next paragraph |
| Q05 · table: DPDP Act's maximum penalty for failing to keep security safeguards | miss | **8** | the penalty schedule has no ruling lines, so it isn't detected as a table; structure packs it into a 685-token chunk with the Schedule's other text, a fixed window happens to isolate the rows |
| Q22 · scan: the 2010 amendment's definition of "beneficial owner" | **7** | miss | in the 2-page OCR'd notification the "Explanation" clause stays whole in one structure chunk; the 500-token window cuts it in two |

### 6.2 the bigger lever: how you search the index

the failure analysis (§7) kept pointing at exact terms and numbers ("NBFC-MFI", "rule 9A", "25 per cent"), which is where pure vectors are weakest. so, on the same structure-aware index: BM25 fused with the vectors (reciprocal rank fusion), and a cross-encoder re-ranking the top 20 (jina-reranker-v1-turbo, local ONNX).

| setup | original R@3 / R@5 / R@10 / MRR | held-out R@3 / R@5 / R@10 / MRR | per query |
|---|---|---|---|
| dense | 0.56 / 0.76 / 0.84 / 0.575 | 0.50 / 0.70 / 0.80 / 0.483 | 17–35 ms |
| dense + rerank | 0.72 / 0.80 / 0.88 / 0.652 | 0.60 / 0.90 / 1.00 / 0.639 | 1.2–2.2 s |
| **hybrid (BM25 + dense)** | **0.72 / 0.80 / 0.80 / 0.585** | **0.80 / 0.90 / 1.00 / 0.598** | **25–48 ms** |
| hybrid + rerank | 0.68 / 0.72 / 0.84 / 0.584 | 0.60 / 0.80 / 1.00 / 0.627 | 1.4–2.5 s |

<p class="caption">takeaway: hybrid is the cheap win (+16 points R@3 on the original set, +30 on the held-out set, ~10 ms more). latency measured on the laptop under load, CPU only. the reranker helps pure vectors but costs over a second per query on CPU and doesn't add anything on top of hybrid → ship hybrid.</p>

with fixed chunks the hybrid numbers are about the same (original 0.76 / 0.80 / 0.84 / 0.568, held-out 0.80 / 0.90 / 0.90 / 0.658) → on this corpus **how you search matters more than how you chunk**.

### 6.3 parsing quality

- **10 random pages** (seed 7) read against their page images: 10/10 with no lost or reordered body text, 2 small defects (a table header line duplicated as loose text; "Non- Banking" where a line-break hyphen sits before a capital). `eval/parsing_check/`
- **OCR word accuracy**, hand transcription of 2 real Gazette scans (864 words): 97.5% (2015 notification, mean confidence 94) and 93.6% (degraded two-column 2010 notification, confidence 87). 5 synthetic scans: 93.4–99.7%. no page fell under the confidence-60 alarm.
- **cleaning**: 935 running-header / footer / page-number lines removed, all inside the top or bottom 9% of their page; before/after for the DPDP Act p2 in `eval/parsing_check/`. 842 Hindi blocks kept out, 2 broken text-layer pages re-read by OCR.
- **two-column**: the RBI Bulletin p6 and the 2010 Gazette scan come out left column → right column, checked against the images.

### 6.4 efficiency (MacBook Air M2, 8 GB RAM, CPU only)

| | structure-aware | fixed |
|---|---|---|
| full run, 827 pages | 341 s → **41 s per 100 pages** | 386 s → 46 s per 100 pages |
| parse + clean + chunk / embed | 139 s / 200 s | 134 s / 250 s |
| a scanned page (300-dpi OCR + embed) | ~2.9 s | ~2.9 s |
| chunks · tokens embedded · peak memory | 715 · 384K · 1.3 GB | 877 · 476K · 1.6 GB |
| index on disk | 17.9 MB for both collections | |
| query latency | dense 17–35 ms · hybrid 25–48 ms · + rerank 1.2–2.5 s | |
| embedding cost | $0 (local). at a hosted $0.02 / 1M tokens: $0.011 per 1,000 chunks, $0.008 for the corpus | |

### 6.5 robustness

- run 1 (`logs/run1.log`): 35 files, 0 failed. **run 2, nothing changed** (`logs/run2_rerun.log`): 35/35 skipped on sha256 + pipeline version, +0 chunks, **0 duplicates**, 0.3 s. same for the fixed collection.
- revised circular (simulated: a page appended to the Muthoot rate policy): hash changed → its 6 old chunks deleted, 6 new ones added, 0 duplicates (`logs/run3_revised_circular.log`); restoring the original reversed it, the other 34 files untouched (`run4`).
- superseded versions: the 2025 KYC and credit-facilities Directions switch 139 chunks of their older versions to `is_current=false`; normal search hides them, `--include-superseded` brings them back (`demo/03`).
- a pipeline upgrade (v1.1 → v1.2) re-processes every file instead of silently keeping stale chunks.

## 7. failure analysis: where parsing hurt retrieval, and what I did

| what went wrong | evidence | what I did |
|---|---|---|
| big tables packed into 800-token chunks → one row's meaning averaged away | Q03 (risk weight on consumer credit): gold chunk ranked 23 | tables > 400 tokens → balanced row groups, header repeated, one chunk each → table questions R@3 **0.40 → 0.80** |
| the clause pattern ran case-insensitive, so Gazette margin notes ("24 of 1997.") opened sections, and titles came out as "18." | section titles of v1.1 chunks | keywords case-insensitive only, numbered clauses must start with a capital; titles = number + first sentence, under the current heading |
| running heads survived: Gazette heads straddle the 9% line, and OCR spells them differently on every page | DPDP Act chunks starting with "THE GAZETTE OF INDIA EXTRAORDINARY" | line-level positions; fuzzy clustering for the top zone only, exact matching for footers |
| the fix above then deleted real footnotes ("1 Amended vide circular ...") | caught while checking the KYC 2016 cleaning | digits normalised only on short lines, never fuzzy at the bottom → only page numbers go |
| Hindi pages: English OCR → junk, a legacy-font text layer → Latin gibberish | OCR confidence 32–39 instead of 85–91 | `eng+hin` OCR, broken-layer detector, Hindi blocks kept out (their English twin is in the same notification) |
| scanned amendments lose to the consolidated rules | Q22–Q25 (gold on a scan): dense R@3 0/4; the consolidated PML Rules contain the amended text and outrank 2-page notifications | not a parsing bug, the same words are in two documents → link each amendment to the consolidated text it changes (version metadata), or answer from the consolidated version |
| tables without ruling lines aren't detected | the DPDP penalty schedule comes out as plain text (Q05: dense rank 13) | hybrid brings it to rank 5 (BM25 matches "security safeguards" and "penalty" exactly); a layout model (table transformer / pymupdf4llm) would fix the extraction itself |
| the brief's own example query | "cash disbursement limit for secured loans": dense puts the 2017 ₹20,000 cash circular at rank 5, behind the 2025 Directions' "loan disbursal" clause (a bank-account rule) | the reranker fixes it (rank **1**: it reads the circular's "Disbursal of loan amount in cash ... the relevant threshold under the Income Tax Act, 1961 is Rupees twenty thousand" together with the question), hybrid alone makes it worse (out of the top 10: BM25 rewards "loan", "disbursement", "secured" in dozens of RBI chunks) → the case for hybrid + rerank once a GPU makes the reranker affordable |
| a pure paraphrase | Q09 "before we brand a borrower a cheat ..." (source: "a reasonable time of not less than 21 days to the Persons / Entities on whom the SCN was served to respond", i.e. the show-cause notice before an account is classified as fraud): missed by every setup | the question shares no key word with the source → query expansion ("cheat" → fraud / wilful defaulter) or an LLM rewrite of the question before search |


## 8. scaling notes

**100,000 documents** (this corpus averages 24 pages and 464 embedded tokens a page → ~2.4M pages, ~1.1B tokens, ~2M chunks):

- index → a Qdrant server or cluster with HNSW instead of embedded exact search, scalar quantisation for the vectors (768 floats × 2M ≈ 6 GB raw → ~1.5 GB as int8), payload indexes on issuer, doc_id, is_current, issue_date, plus BM25 as sparse vectors in the same collection so hybrid search runs server-side
- ingestion → a queue (one job per file) with parallel workers. this laptop does ~0.4 s per text page and ~2.9 s per scanned page → ~11 CPU-days for 2.4M pages, so 32 workers ≈ a weekend; OCR on its own pool. embeddings on a GPU or a hosted API (~$0.02 per 1M tokens → ~$22 for the whole corpus once). after that, only changed files re-run thanks to the hash check
- quality → you can't hand-check 100k files: sample-based parsing QA per source, OCR confidence and Devanagari/garbled-layer rates tracked per run, alerts when a source's rates jump
- retrieval → hybrid by default (§6.2 shows why); a reranker only once it runs on a GPU (1.2–2.5 s per query on this CPU) or after tuning on the team's own question logs

**superseded or withdrawn circulars** → already handled at small scale: a new version listed with `supersedes` flips the old one to `is_current=false` (kept for "what did the rule say in 2023?" audits, hidden from normal search), a changed file is deleted-and-replaced by doc_id, and `--prune` removes withdrawn ones. at scale the manifest becomes a document registry (doc_id, version, effective_from, withdrawn_on) fed from the regulator's notification feed, and search adds an `effective_on` date filter. a partial amendment (like the 2015 notification that changes "thirty days" to "ninety days" in rule 9A) should link to the consolidated text it amends; this corpus shows why: the consolidated rules now say 180 days, so the 2015 amendment alone would give a stale answer.

## 9. access control + privacy

putting internal policies into one shared index → the index becomes the leak. a vector store returns whatever is nearest, so a recovery-team chunk or a draft policy can surface for anyone who asks the right question, and embeddings can be partly inverted back to text.

- tag every chunk with an owner + audience (public regulation / internal / restricted) at ingestion and **filter on the user's groups inside the query**, never after retrieval
- separate collections (or tenants) for restricted material, encryption at rest, audit log of who retrieved what
- keep personal data out: borrower names, account numbers or KYC documents must never be ingested; run a PII scan in the clean stage and drop or mask hits (DPDP Act 2023 → purpose limitation, and a breach has to be reported to the Data Protection Board within 72 hours under the 2025 Rules, which is literally one of the documents in this index)
- if hosted embedding or LLM APIs are used later → data-processing terms and India data-residency need checking first; this build keeps everything local


## 10. limitations + reproducibility

- 25 + 10 questions: one question moves recall by 4 / 10 points, so differences under ~10 points are noise. a real decision needs ~200 questions from the compliance team's actual tickets.
- the v1.2 fixes and the hybrid / rerank setups were chosen **after** reading v1.1 failures on the original 25 → the 10 held-out questions (written before any v1.2 number existed, from pages the 25 don't use) are the unbiased check. they agree with the direction of every change.
- English-only index: Hindi-only content isn't searchable (needs a multilingual embedder, e.g. bge-m3).
- reproducible: every setting is in `src/config.yaml`; corpus pinned by sha256 in the manifest; models nomic-embed-text-v1.5-Q (fastembed 0.9.1) and jina-reranker-v1-turbo-en; qdrant-client 1.20.0, PyMuPDF 1.28.0, Tesseract 5.5.3 (`eng+hin`); random seeds: page sample 7, synthetic OCR pages 11. chunking and embedding are deterministic, so a rebuild gives the same point ids.
