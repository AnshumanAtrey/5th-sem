"""
Optional Live LLM-as-a-Judge Adapter for Official `ragas` Library (v0.2+)
-----------------------------------------------------------------------
This module demonstrates that `outputs/ragas_input_table.json` conforms 1:1
to the official RAGAS `SingleTurnSample` / `EvaluationDataset` schema.

Usage (requires `pip install ragas langchain-openai` and `OPENAI_API_KEY`):
    python3 src/official_ragas_adapter.py --config C --judge gpt-4o-mini
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_TABLE = BASE_DIR / "outputs" / "ragas_input_table.json"


def run_official_ragas(config_id: str, judge_model: str) -> None:
    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Export OPENAI_API_KEY to run live LLM-judged RAGAS, "
            "or use `python3 src/run_evaluation.py` for offline deterministic evaluation."
        )

    from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    from ragas import EvaluationDataset, SingleTurnSample, evaluate
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.llms import LangchainLLMWrapper
    from ragas.metrics import (
        Faithfulness,
        LLMContextPrecisionWithReference,
        LLMContextRecall,
        ResponseRelevancy,
    )

    rows = json.loads(INPUT_TABLE.read_text(encoding="utf-8"))
    selected = [r for r in rows if r["config"] == config_id]

    samples = [
        SingleTurnSample(
            user_input=r["user_input"],
            retrieved_contexts=r["retrieved_contexts"],
            response=r["response"],
            reference=r["reference"],
        )
        for r in selected
    ]
    dataset = EvaluationDataset(samples=samples)

    judge_llm = LangchainLLMWrapper(ChatOpenAI(model=judge_model, temperature=0))
    judge_emb = LangchainEmbeddingsWrapper(OpenAIEmbeddings(model="text-embedding-3-small"))

    result = evaluate(
        dataset=dataset,
        metrics=[
            Faithfulness(llm=judge_llm),
            ResponseRelevancy(llm=judge_llm, embeddings=judge_emb),
            LLMContextPrecisionWithReference(llm=judge_llm),
            LLMContextRecall(llm=judge_llm),
        ],
    )
    df = result.to_pandas()
    out_path = BASE_DIR / "outputs" / f"official_ragas_{config_id}_{judge_model}.csv"
    df.to_csv(out_path, index=False)
    print(f"Saved official RAGAS results for Config {config_id} (judge={judge_model}) to {out_path}")
    print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run official LLM-judged RAGAS on exported input table.")
    parser.add_argument("--config", choices=["A", "B", "C", "D"], default="C")
    parser.add_argument("--judge", default="gpt-4o-mini")
    args = parser.parse_args()
    run_official_ragas(args.config, args.judge)
