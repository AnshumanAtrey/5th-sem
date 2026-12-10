# Assignment_1_2 · Applied LLM Engineering

Lisa · LLMs, RAG & Agentic AI (Dr. Dipanjan Biswas) · 10 marks · was due 3 Nov 2026 13:50 IST (Lisa still takes it, flagged late) · brief: [`question.pdf`](question.pdf)

two case studies, one ZIP:

| | case study | syllabus topic | folder |
|---|---|---|---|
| 1 | **ClaimFast**: triage + field extraction for motor-insurance claim messages | zero-shot vs few-shot vs chain-of-thought | [`CS1_ClaimFast/`](CS1_ClaimFast/) |
| 2 | **PolicyLens**: ingestion pipeline for regulatory circulars + policy PDFs | parse, chunk, embed, index PDFs in a vector DB | [`CS2_PolicyLens/`](CS2_PolicyLens/) |

layout follows the brief's "combined submission pack" exactly (`report_CS*.pdf`, `prompts/`, `data/`, `outputs/`, `code/`, `error_analysis.xlsx`, `demo/` · `src/`, `eval/`, `logs/`, `evidence/`).

## stack

- **CS1** → Anthropic API, official `anthropic` SDK. main run on `claude-haiku-4-5` at temperature 0 (pinned to API version 2023-06-01, the only route that still accepts it) with thinking off, so chain-of-thought is actually the thing being tested. extension: the same prompts on `claude-haiku-5-5`.
- **CS2** → PyMuPDF + Tesseract + nomic-embed-text-v1.5 (local ONNX) + Qdrant local mode. no paid service, no key.
- keys live in `.env` (git-ignored), see [`.env.example`](.env.example). `tools/` has the md → PDF and screenshot helpers (headless Edge) used for the reports and demos.

## build the submission ZIP

`<RollNo>_<Name>_Submission.zip` → `150096724029_AnshumanAtrey_Submission.zip` with `CS1_ClaimFast/` + `CS2_PolicyLens/` (no PDFs over the size limit, no `.env`, no index, no caches).
