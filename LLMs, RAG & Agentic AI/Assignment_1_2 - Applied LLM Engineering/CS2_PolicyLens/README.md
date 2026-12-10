# PolicyLens · ingestion pipeline

regulatory circulars + policy PDFs → parse → clean → chunk → enrich → embed → index, so a compliance analyst gets the right passage with its document, page and section in seconds. answer generation is out of scope.

stack: PyMuPDF (text, layout, tables) · Tesseract (OCR for scanned pages) · tiktoken (chunk sizes) · nomic-embed-text-v1.5 quantised ONNX via fastembed (768-d, 8192-token window, CPU, no API key) · Qdrant local mode (cosine). nothing here needs a paid service.

## setup (≈10 min, most of it the model + corpus download)

```bash
cd CS2_PolicyLens
brew install tesseract                 # or apt-get install tesseract-ocr ; OCR for scanned pages
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r src/requirements.txt
cd src
python fetch_corpus.py                 # downloads every PDF listed in ../data/manifest.csv into ../data/pdfs/
```

the embedding model (~130 MB) downloads on the first ingest into `~/.cache/fastembed`.

## run

```bash
# ingest with both chunking strategies (one collection each, everything else identical)
python ingest.py --input data/pdfs --manifest data/manifest.csv --collection policylens_v1        --log logs/run1.log
python ingest.py --input data/pdfs --manifest data/manifest.csv --collection policylens_v1_fixed  --log logs/run1_fixed.log
# idempotency check: a second run must add nothing
python ingest.py --input data/pdfs --manifest data/manifest.csv --collection policylens_v1        --log logs/run2_rerun.log

python search.py "cash disbursement limit for secured loans" --top_k 5 --filter issuer=RBI
python search.py "maximum loan-to-value ratio for a gold loan of 2 lakh" --top_k 5 --filter issuer=RBI --mode hybrid --show-page
python search.py "..." --include-superseded      # old versions are hidden unless asked for

python evaluate.py --all               # 25 gold + 10 held-out questions x both chunkings x dense / dense+rerank / hybrid / hybrid+rerank
                                       # -> eval/metrics.csv, eval/retrieval_log.csv, eval/disagreements.md
python parsing_check.py sample         # 10 random pages: image + parsed text, for the manual check
python parsing_check.py ocr            # OCR word accuracy (hand transcriptions + synthetic scans)
python index_stats.py                  # evidence/index_export.json + index_summary.md
```

(`--input`, `--manifest` and `--log` are relative to `CS2_PolicyLens/`.)

expected `search.py` output: one block per hit, `rank. score | document title (issuer, date) | page range | section`, then the first 200 characters of the chunk, e.g.

```
1. score 0.033 | Reserve Bank of India (Non-Banking Financial Companies – Credit Facilities) Directions, 2025 (RBI, 2025-11-28) | p.31-32 | section: C. Valuation and Assaying of Gold and Silver collateral › 42. For the purpose of valuation ...
   42. For the purpose of valuation, only the intrinsic value of the gold or silver contained in the eligible collateral shall be reckoned ...
```

`--mode dense` (default) is vectors only; `--mode hybrid` fuses BM25 with the vectors (reciprocal rank fusion) and is the recommended setting (report §6.2); `--rerank` adds a local cross-encoder over the top 20 (≈1.2 s a query on CPU).

## what each stage does

| stage | module | what happens | key decision |
|---|---|---|---|
| 1 parse | `parse.py` | text blocks per page with font size/weight; tables via `find_tables` → markdown; two-column pages read left column then right; page with < 60 chars of text (or a page-sized scan image) → Tesseract at 300 dpi | PyMuPDF: fast, gives bboxes + tables; Tesseract: free, has the language data; mean word confidence < 60 is logged |
| 2 clean | `clean.py` | running headers/footers (a top/bottom line repeated on ≥ 40% of pages), page numbers, soft hyphens, broken hyphenation, wrapped lines | every removed line is counted and logged, removal only happens inside the top/bottom 9% of the page |
| 3 chunk | `chunk.py` | **fixed**: 500-token windows, 100 overlap · **structure**: split at headings / numbered clauses, packed to 300-800 tokens, tables kept whole (big tables split by rows with the header repeated) | compared with identical parser, cleaner, embedder and index |
| 4 enrich | `enrich.py` | doc_id, title, issuer, issue_date, url, page_start/end, section_title, source_hash, supersedes, is_current, has_table, ocr, ... | filtering (issuer, date, is_current, has_table), citation (title, pages, section, url), versions (source_hash, supersedes, ingested_at) |
| 5 embed | `embed.py` | batches of 16, L2-normalised, retry with back-off | 8192-token window, so 800-token chunks are never truncated (MiniLM stops at 256) |
| 6 index | `index.py` | Qdrant collection, cosine, deterministic point ids | local mode = exact search; the same code on a Qdrant server uses HNSW (m 16, ef_construct 100) |
| 7 operate | `ingest.py` | sha256 per file: unchanged → skipped, changed → old chunks deleted then new ones added, `supersedes` → old version marked `is_current=false`, `--prune` drops withdrawn files; log + error report + run summary | re-runs are idempotent: same file version → same point ids → no duplicates |

## known limitations

- table detection relies on ruling lines / alignment; borderless tables in scans come through as plain OCR text
- two-column detection is a geometric heuristic per page (two text clusters either side of the middle); unusual layouts fall back to top-to-bottom order
- Qdrant local mode is exact search on one machine: fine for this corpus, not for 100,000 documents (see the report's scaling notes)
- OCR is English only (`ocr_lang: eng`); Hindi pages of bilingual circulars are skipped by the model's vocabulary, not translated
- the PDFs themselves are not in the ZIP (size); `fetch_corpus.py` re-downloads them from the manifest URLs
