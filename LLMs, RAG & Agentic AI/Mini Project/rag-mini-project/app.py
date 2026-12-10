"""
Lakshmi Textile Export Compliance Helpdesk — Interactive Viva Presentation Server
FastAPI backend serving:
  - Precomputed 44-question × 4-config RAGAS evaluation dashboard & charts
  - 10-case Human vs RAGAS Disagreement Audit & Judge-Model Limitations
  - 1-Page Executive Recommendation Memo & Next Experiments
  - LIVE side-by-side query runner across Configs A, B, C, and D during Viva Q&A!

Run:
    uvicorn app:app --host 127.0.0.1 --port 8000 --reload
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from src.rag_engine import CONFIG_SPECS, USD_TO_INR, ComplianceRAGEngine
from src.ragas_evaluator import LocalRAGASEvaluator

DATA_DIR = BASE_DIR / "data"
OUT_DIR = BASE_DIR / "outputs"
DELIV_DIR = BASE_DIR / "deliverables"
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="Lakshmi Textile Export Compliance Helpdesk — RAGAS Evaluation Demo",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

if (OUT_DIR / "charts").exists():
    app.mount("/charts", StaticFiles(directory=str(OUT_DIR / "charts")), name="charts")

# Lazy-initialized shared RAG engine for instant live viva queries
_engine: Optional[ComplianceRAGEngine] = None
_evaluator: Optional[LocalRAGASEvaluator] = None
_eval_lookup: Dict[str, Dict[str, Any]] = {}


def get_engine_and_evaluator() -> tuple[ComplianceRAGEngine, LocalRAGASEvaluator]:
    global _engine, _evaluator, _eval_lookup
    if _engine is None:
        _engine = ComplianceRAGEngine()
        _evaluator = LocalRAGASEvaluator(_engine)
        ds_path = DATA_DIR / "eval_dataset.json"
        if ds_path.exists():
            ds = json.loads(ds_path.read_text(encoding="utf-8"))
            _eval_lookup = {item["question"].strip().lower(): item for item in ds}
    assert _evaluator is not None
    return _engine, _evaluator


class LiveQueryRequest(BaseModel):
    question: str = Field(..., min_length=4, max_length=600)
    reference_answer: Optional[str] = None
    category: Optional[str] = None


@app.get("/", response_class=HTMLResponse)
def serve_index() -> HTMLResponse:
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend index.html not found.")
    return HTMLResponse(index_path.read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {"status": "ok", "project": "Lakshmi Textile Export Compliance Helpdesk"}


@app.get("/api/summary")
def get_summary() -> Dict[str, Any]:
    path = OUT_DIR / "summary_metrics.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Run `python3 src/run_evaluation.py` first.")
    data = json.loads(path.read_text(encoding="utf-8"))
    data["config_specs"] = {
        cid: {
            "id": s.id,
            "name": s.name,
            "chunk_size": s.chunk_size,
            "chunk_overlap": s.chunk_overlap,
            "retrieval_mode": s.retrieval_mode,
            "initial_k": s.initial_k,
            "final_k": s.final_k,
            "use_reranker": s.use_reranker,
            "generator_tier": s.generator_tier,
            "description": s.description,
        }
        for cid, s in CONFIG_SPECS.items()
    }
    return data


@app.get("/api/dataset")
def get_dataset() -> List[Dict[str, Any]]:
    path = DATA_DIR / "eval_dataset.json"
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/corpus")
def get_corpus() -> List[Dict[str, Any]]:
    docs = []
    for p in sorted((DATA_DIR / "corpus").glob("*.md")):
        raw = p.read_text(encoding="utf-8")
        first_line = raw.splitlines()[0].lstrip("# ").strip() if raw else p.stem
        docs.append({
            "filename": p.name,
            "title": first_line,
            "word_count": len(raw.split()),
            "content": raw,
        })
    return docs


@app.get("/api/results")
def get_results(config: Optional[str] = None, category: Optional[str] = None) -> List[Dict[str, Any]]:
    path = OUT_DIR / "scored_results_detailed.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Detailed results not found.")
    rows: List[Dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
    if config:
        rows = [r for r in rows if r["config"] == config.upper()]
    if category:
        rows = [r for r in rows if r["category"] == category.lower()]
    return rows


@app.get("/api/audit")
def get_manual_audit() -> Dict[str, Any]:
    path = OUT_DIR / "manual_audit_10_cases.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Manual audit file not found.")
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/memo")
def get_memo() -> Dict[str, Any]:
    path = DELIV_DIR / "recommendation_memo.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Recommendation memo not found.")
    return {"markdown": path.read_text(encoding="utf-8")}


@app.get("/api/download/{artifact}")
def download_artifact(artifact: str) -> FileResponse:
    allowed = {
        "eval_dataset.csv": DATA_DIR / "eval_dataset.csv",
        "ragas_input_table.csv": OUT_DIR / "ragas_input_table.csv",
        "scored_results_detailed.csv": OUT_DIR / "scored_results_detailed.csv",
        "summary_metrics.csv": OUT_DIR / "summary_metrics.csv",
        "recommendation_memo.md": DELIV_DIR / "recommendation_memo.md",
    }
    if artifact not in allowed or not allowed[artifact].exists():
        raise HTTPException(status_code=404, detail="Artifact not found.")
    return FileResponse(str(allowed[artifact]), filename=artifact)


@app.post("/api/live-query")
def live_query(req: LiveQueryRequest) -> Dict[str, Any]:
    engine, evaluator = get_engine_and_evaluator()
    q_clean = req.question.strip()

    matched_eval = _eval_lookup.get(q_clean.lower())
    ref_ans = req.reference_answer or (matched_eval["reference_answer"] if matched_eval else None)
    category = req.category or (matched_eval["category"] if matched_eval else "custom")
    gold_docs = matched_eval.get("gold_docs", []) if matched_eval else []
    key_facts = matched_eval.get("key_facts", []) if matched_eval else []

    results_out: Dict[str, Any] = {}
    for cid in ["A", "B", "C", "D"]:
        res = engine.run_config(cid, q_clean)
        d = res.to_dict()
        d["cost_per_100_usd"] = round(res.est_cost_usd * 100.0, 4)
        d["cost_per_100_inr"] = round(res.est_cost_usd * 100.0 * USD_TO_INR, 2)

        if ref_ans:
            sc = evaluator.evaluate(res, ref_ans, category, gold_docs, key_facts)
            d["ragas"] = sc.to_dict()
        else:
            f_sc, _ = evaluator.score_faithfulness(res.answer, res.retrieved_texts(), res.abstained)
            ar_sc, _ = evaluator.score_answer_relevancy(res.question, res.answer, res.abstained)
            d["ragas"] = {
                "faithfulness": round(f_sc, 4),
                "answer_relevancy": round(ar_sc, 4),
                "context_precision": None,
                "context_recall": None,
                "weighted_composite": None,
            }
        results_out[cid] = d

    return {
        "question": q_clean,
        "matched_eval_id": matched_eval["id"] if matched_eval else None,
        "category": category,
        "reference_answer": ref_ans,
        "configs": results_out,
    }
