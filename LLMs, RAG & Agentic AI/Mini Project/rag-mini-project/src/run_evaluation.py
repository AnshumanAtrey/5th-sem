"""
Lakshmi Textile Export Compliance Helpdesk — Full RAGAS Evaluation Runner
Runs all 44 evaluation questions across Configs A, B, C, and D, computes RAGAS metrics,
records latency & approximate cost per 100 questions, exports RAGAS-ready tables,
and generates publication-ready comparison charts (Radar, Grouped Bar, Cost-Quality, Heatmap).
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.rag_engine import CONFIG_SPECS, USD_TO_INR, ComplianceRAGEngine
from src.ragas_evaluator import LocalRAGASEvaluator

DATA_DIR = BASE_DIR / "data"
OUT_DIR = BASE_DIR / "outputs"
CHARTS_DIR = OUT_DIR / "charts"


def export_eval_csv(dataset: List[Dict[str, Any]]) -> None:
    csv_path = DATA_DIR / "eval_dataset.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["id", "category", "question", "reference_answer", "gold_docs", "key_facts"],
        )
        writer.writeheader()
        for row in dataset:
            writer.writerow({
                "id": row["id"],
                "category": row["category"],
                "question": row["question"],
                "reference_answer": row["reference_answer"],
                "gold_docs": "; ".join(row.get("gold_docs", [])),
                "key_facts": "; ".join(row.get("key_facts", [])),
            })


def generate_charts(summary: Dict[str, Any], df_all: pd.DataFrame) -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    configs = ["A", "B", "C", "D"]
    colors = {
        "A": "#64748B",  # Slate
        "B": "#F59E0B",  # Amber
        "C": "#0EA5E9",  # Sky Teal
        "D": "#4F46E5",  # Deep Indigo
    }
    labels_short = {
        "A": "Config A\n(256/32, k=4, Small)",
        "B": "Config B\n(512/64, k=6, Small)",
        "C": "Config C\n(512/64, 6→3 Rerank, Small)",
        "D": "Config D\n(512/64, 6→3 Rerank, Larger)",
    }

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.9,
        "figure.dpi": 180,
    })

    # 1. Grouped Bar Chart — Core 4 RAGAS Metrics (Answerable + Overall Faithfulness)
    metrics_keys = [
        ("faithfulness_all", "Faithfulness\n(All 44 Qs)"),
        ("answer_relevancy_ans", "Answer Relevancy\n(Answerable Qs)"),
        ("context_precision_ans", "Context Precision\n(Answerable Qs)"),
        ("context_recall_ans", "Context Recall\n(Answerable Qs)"),
        ("abstention_acc", "Unanswerable\nAbstention Acc."),
    ]
    x = np.arange(len(metrics_keys))
    width = 0.19

    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    for i, cid in enumerate(configs):
        vals = [summary["configs"][cid][mk] for mk, _ in metrics_keys]
        bars = ax.bar(
            x + (i - 1.5) * width,
            vals,
            width,
            label=f"Config {cid}",
            color=colors[cid],
            edgecolor="white",
            linewidth=0.8,
            zorder=3,
        )
        for bar, v in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                v + 0.015,
                f"{v:.2f}",
                ha="center",
                va="bottom",
                fontsize=7.8,
                fontweight="bold",
                color="#1E293B",
            )

    ax.set_ylabel("Score (0.0 – 1.0)", fontsize=10.5, fontweight="bold", color="#0F172A")
    ax.set_title(
        "Lakshmi Textile Export Compliance Helpdesk — RAGAS Metric Comparison (Configs A–D)",
        fontsize=12.5,
        fontweight="bold",
        color="#0F172A",
        pad=14,
    )
    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl in metrics_keys], fontsize=9.5, color="#334155")
    ax.set_ylim(0, 1.12)
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#94A3B8", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(
        title="Configuration",
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#E2E8F0",
        ncol=4,
        loc="upper right",
        fontsize=9,
    )
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "grouped_bar_comparison.png", bbox_inches="tight")
    plt.close(fig)

    # 2. Radar Chart — 5-Dimension Profile
    radar_metrics = [
        ("faithfulness_all", "Faithfulness"),
        ("answer_relevancy_ans", "Answer\nRelevancy"),
        ("context_precision_ans", "Context\nPrecision"),
        ("context_recall_ans", "Context\nRecall"),
        ("abstention_acc", "Abstention\nAccuracy"),
    ]
    N = len(radar_metrics)
    angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(7.6, 6.8), subplot_kw=dict(polar=True))
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)

    for cid in configs:
        vals = [summary["configs"][cid][mk] for mk, _ in radar_metrics]
        vals += vals[:1]
        ax.plot(angles, vals, color=colors[cid], linewidth=2.3, marker="o", markersize=5.5, label=f"Config {cid}")
        ax.fill(angles, vals, color=colors[cid], alpha=0.10)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels([lbl for _, lbl in radar_metrics], fontsize=10, fontweight="bold", color="#1E293B")
    ax.set_ylim(0, 1.05)
    ax.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(["0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=8, color="#64748B")
    ax.grid(color="#CBD5E1", linestyle="--", linewidth=0.7)
    ax.set_title(
        "Multi-Dimensional RAGAS Profile — Configs A, B, C, D",
        fontsize=12.5,
        fontweight="bold",
        color="#0F172A",
        pad=22,
    )
    ax.legend(loc="upper right", bbox_to_anchor=(1.25, 1.10), frameon=True, facecolor="#F8FAFC", edgecolor="#E2E8F0")
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "radar_comparison.png", bbox_inches="tight")
    plt.close(fig)

    # 3. Quality vs Cost & Latency Trade-off Chart (Dual Panel)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.9))

    # Left: Cost per 100 Qs (USD) vs Weighted Compliance Quality
    label_offsets = {
        "A": (0.03, 0.095),
        "B": (0.05, -0.075),
        "C": (0.09, 0.015),
        "D": (-0.17, -0.135),
    }
    for cid in configs:
        c_data = summary["configs"][cid]
        cost_100 = c_data["cost_per_100_usd"]
        qual = c_data["compliance_quality_index"]
        lat = c_data["avg_latency_ms"]
        ax1.scatter(cost_100, qual, s=lat * 0.34, color=colors[cid], alpha=0.88, edgecolors="#0F172A", linewidth=1.3, zorder=4)
        ox, oy = label_offsets[cid]
        ax1.annotate(
            f"Config {cid}\n(${cost_100:.3f}/100Q | Q={qual:.3f})",
            xy=(cost_100, qual),
            xytext=(cost_100 + ox, qual + oy),
            fontsize=8.3,
            fontweight="bold",
            color="#0F172A",
            arrowprops=dict(arrowstyle="-", color="#94A3B8", lw=0.9, shrinkA=0, shrinkB=7),
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#E2E8F0", alpha=0.92),
            zorder=5,
        )
    ax1.set_xlim(-0.02, 0.64)
    ax1.set_xlabel("Approx. Cost per 100 Questions (USD)", fontsize=10, fontweight="bold", color="#0F172A")
    ax1.set_ylabel("Compliance Quality Index (0 – 1)", fontsize=10, fontweight="bold", color="#0F172A")
    ax1.set_title("Quality vs Cost (Bubble Size = Avg Latency)", fontsize=11, fontweight="bold", color="#0F172A")
    ax1.set_ylim(0.55, 1.02)
    ax1.grid(True, linestyle="--", alpha=0.45)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right: Latency Bar (Retrieval + Generation stacked)
    ret_ms = [summary["configs"][cid]["avg_retrieval_ms"] for cid in configs]
    gen_ms = [summary["configs"][cid]["avg_generation_ms"] for cid in configs]
    x_pos = np.arange(len(configs))
    ax2.bar(x_pos, ret_ms, width=0.52, label="Retrieval + Rerank (ms)", color="#0EA5E9", zorder=3)
    ax2.bar(x_pos, gen_ms, width=0.52, bottom=ret_ms, label="LLM Generation (ms)", color="#4F46E5", alpha=0.85, zorder=3)
    for i, (r_v, g_v) in enumerate(zip(ret_ms, gen_ms)):
        tot = r_v + g_v
        ax2.text(i, tot + 30, f"{tot:.0f} ms", ha="center", va="bottom", fontsize=9, fontweight="bold", color="#0F172A")
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels([f"Config {c}" for c in configs], fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("Average Latency per Question (ms)", fontsize=10, fontweight="bold", color="#0F172A")
    ax2.set_title("End-to-End Latency Breakdown", fontsize=11, fontweight="bold", color="#0F172A")
    ax2.set_ylim(0, max(r + g for r, g in zip(ret_ms, gen_ms)) * 1.2)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(frameon=True, facecolor="#F8FAFC", edgecolor="#E2E8F0", loc="upper left", fontsize=8.5)

    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "cost_quality_tradeoff.png", bbox_inches="tight")
    plt.close(fig)

    # 4. Category Performance Breakdown Chart (Faithfulness + Context Recall by Question Type)
    cats = ["factual", "multi_passage", "numeric", "unanswerable"]
    cat_labels = ["Factual\n(n=14)", "Multi-Passage\n(n=12)", "Numeric\n(n=10)", "Unanswerable\n(n=8)"]
    fig, ax = plt.subplots(figsize=(10.2, 5.0))
    x_c = np.arange(len(cats))
    for i, cid in enumerate(configs):
        vals = []
        for cat in cats:
            sub = df_all[(df_all["config"] == cid) & (df_all["category"] == cat)]
            if cat == "unanswerable":
                vals.append(float(sub["abstained"].mean()))
            else:
                # Mean of Faithfulness & Answer Relevancy & Context Precision & Context Recall
                vals.append(float(sub[["faithfulness", "answer_relevancy", "context_precision", "context_recall"]].mean(axis=1).mean()))
        bars = ax.bar(x_c + (i - 1.5) * width, vals, width, label=f"Config {cid}", color=colors[cid], edgecolor="white", zorder=3)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.015, f"{v:.2f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax.set_xticks(x_c)
    ax.set_xticklabels(cat_labels, fontsize=9.5, fontweight="bold")
    ax.set_ylabel("Category Performance Score (0 – 1)", fontsize=10, fontweight="bold")
    ax.set_title("Performance by Question Type (RAGAS Mean for Answerable; Abstention Acc. for Unanswerable)", fontsize=11, fontweight="bold", pad=12)
    ax.set_ylim(0, 1.12)
    ax.grid(axis="y", linestyle="--", alpha=0.45, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(ncol=4, loc="upper right", frameon=True, facecolor="#F8FAFC")
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "category_breakdown.png", bbox_inches="tight")
    plt.close(fig)


def run_full_evaluation() -> Dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    dataset_path = DATA_DIR / "eval_dataset.json"
    dataset: List[Dict[str, Any]] = json.loads(dataset_path.read_text(encoding="utf-8"))
    export_eval_csv(dataset)

    print(f"Loaded {len(dataset)} evaluation questions. Initializing ComplianceRAGEngine...")
    engine = ComplianceRAGEngine()
    evaluator = LocalRAGASEvaluator(engine)

    ragas_table_rows: List[Dict[str, Any]] = []
    detailed_rows: List[Dict[str, Any]] = []

    for item in dataset:
        qid = item["id"]
        cat = item["category"]
        q_text = item["question"]
        ref_ans = item["reference_answer"]
        gold_docs = item.get("gold_docs", [])
        key_facts = item.get("key_facts", [])

        for cid in ["A", "B", "C", "D"]:
            res = engine.run_config(cid, q_text)
            scores = evaluator.evaluate(res, ref_ans, cat, gold_docs, key_facts)

            # Exact RAGAS SingleTurnSample-compatible table row
            ragas_table_rows.append({
                "question_id": qid,
                "category": cat,
                "config": cid,
                "user_input": q_text,
                "retrieved_contexts": res.retrieved_texts(),
                "response": res.answer,
                "reference": ref_ans,
            })

            detailed_rows.append({
                "question_id": qid,
                "category": cat,
                "config": cid,
                "question": q_text,
                "reference_answer": ref_ans,
                "generated_answer": res.answer,
                "abstained": res.abstained,
                "retrieved_doc_ids": [rc.chunk.doc_id for rc in res.retrieved_chunks],
                "retrieved_chunk_ids": [rc.chunk.chunk_id for rc in res.retrieved_chunks],
                "retrieved_contexts": res.retrieved_texts(),
                "top_dense_score": round(max((rc.dense_score for rc in res.retrieved_chunks), default=0.0), 4),
                "top_rerank_score": round(max((rc.rerank_score for rc in res.retrieved_chunks if rc.rerank_score is not None), default=0.0), 4) if CONFIG_SPECS[cid].use_reranker else None,
                "faithfulness": round(scores.faithfulness, 4),
                "answer_relevancy": round(scores.answer_relevancy, 4),
                "context_precision": round(scores.context_precision, 4),
                "context_recall": round(scores.context_recall, 4),
                "weighted_composite": scores.composite_score(),
                "latency_ms": round(res.latency_ms, 1),
                "retrieval_ms": round(res.retrieval_ms, 1),
                "generation_ms": round(res.generation_ms, 1),
                "input_tokens": res.input_tokens,
                "output_tokens": res.output_tokens,
                "est_cost_usd": round(res.est_cost_usd, 6),
                "diagnostics": scores.diagnostic_notes,
            })

    # Save RAGAS input table (JSON + CSV)
    (OUT_DIR / "ragas_input_table.json").write_text(json.dumps(ragas_table_rows, indent=2), encoding="utf-8")
    with (OUT_DIR / "ragas_input_table.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["question_id", "category", "config", "user_input", "retrieved_contexts", "response", "reference"],
        )
        writer.writeheader()
        for r in ragas_table_rows:
            row_copy = dict(r)
            row_copy["retrieved_contexts"] = json.dumps(r["retrieved_contexts"], ensure_ascii=False)
            writer.writerow(row_copy)

    # Save detailed scored results (JSON + CSV)
    (OUT_DIR / "scored_results_detailed.json").write_text(json.dumps(detailed_rows, indent=2), encoding="utf-8")
    df_all = pd.DataFrame(detailed_rows)
    df_csv = df_all.drop(columns=["retrieved_contexts", "diagnostics"])
    df_csv.to_csv(OUT_DIR / "scored_results_detailed.csv", index=False)

    # Aggregate summary per config (both All 44 Qs & Answerable 36 Qs + Category breakdown)
    summary: Dict[str, Any] = {
        "total_questions": len(dataset),
        "category_counts": df_all[df_all["config"] == "A"]["category"].value_counts().to_dict(),
        "corpus_docs": len(engine.docs),
        "chunk_counts": {
            "256_32": len(engine.indices[(256, 32)]["chunks"]),
            "512_64": len(engine.indices[(512, 64)]["chunks"]),
        },
        "configs": {},
        "by_category": {},
    }

    summary_rows_csv = []
    for cid in ["A", "B", "C", "D"]:
        sub_all = df_all[df_all["config"] == cid]
        sub_ans = sub_all[sub_all["category"] != "unanswerable"]
        sub_unans = sub_all[sub_all["category"] == "unanswerable"]

        faith_all = float(sub_all["faithfulness"].mean())
        rel_all = float(sub_all["answer_relevancy"].mean())
        cp_all = float(sub_all["context_precision"].mean())
        cr_all = float(sub_all["context_recall"].mean())

        faith_ans = float(sub_ans["faithfulness"].mean())
        rel_ans = float(sub_ans["answer_relevancy"].mean())
        cp_ans = float(sub_ans["context_precision"].mean())
        cr_ans = float(sub_ans["context_recall"].mean())

        abstention_acc = float(sub_unans["abstained"].mean())
        false_refusal_rate = float(sub_ans["abstained"].mean())

        # Compliance-weighted quality index (prioritizes Faithfulness & Abstention safety)
        cqi = (
            0.30 * faith_all
            + 0.20 * rel_ans
            + 0.18 * cp_ans
            + 0.17 * cr_ans
            + 0.15 * abstention_acc
        )

        avg_lat = float(sub_all["latency_ms"].mean())
        p95_lat = float(np.percentile(sub_all["latency_ms"], 95))
        avg_ret = float(sub_all["retrieval_ms"].mean())
        avg_gen = float(sub_all["generation_ms"].mean())
        avg_in_tok = float(sub_all["input_tokens"].mean())
        avg_out_tok = float(sub_all["output_tokens"].mean())
        cost_100_usd = float(sub_all["est_cost_usd"].mean() * 100.0)
        cost_100_inr = cost_100_usd * USD_TO_INR

        spec = CONFIG_SPECS[cid]
        cfg_summary = {
            "id": cid,
            "name": spec.name,
            "chunk_size_overlap": f"{spec.chunk_size} / {spec.chunk_overlap}",
            "retrieval": spec.retrieval_mode,
            "top_k": f"{spec.initial_k} -> {spec.final_k}" if spec.use_reranker else str(spec.final_k),
            "reranker": "Yes" if spec.use_reranker else "No",
            "generator": "Larger model" if spec.generator_tier == "large" else "Small model",
            "faithfulness_all": round(faith_all, 4),
            "answer_relevancy_all": round(rel_all, 4),
            "context_precision_all": round(cp_all, 4),
            "context_recall_all": round(cr_all, 4),
            "faithfulness_ans": round(faith_ans, 4),
            "answer_relevancy_ans": round(rel_ans, 4),
            "context_precision_ans": round(cp_ans, 4),
            "context_recall_ans": round(cr_ans, 4),
            "abstention_acc": round(abstention_acc, 4),
            "false_refusal_rate": round(false_refusal_rate, 4),
            "compliance_quality_index": round(cqi, 4),
            "avg_latency_ms": round(avg_lat, 1),
            "p95_latency_ms": round(p95_lat, 1),
            "avg_retrieval_ms": round(avg_ret, 1),
            "avg_generation_ms": round(avg_gen, 1),
            "avg_input_tokens": round(avg_in_tok, 1),
            "avg_output_tokens": round(avg_out_tok, 1),
            "cost_per_100_usd": round(cost_100_usd, 4),
            "cost_per_100_inr": round(cost_100_inr, 2),
        }
        summary["configs"][cid] = cfg_summary
        summary_rows_csv.append(cfg_summary)

        # Per-category breakdown
        summary["by_category"][cid] = {}
        for cat in ["factual", "multi_passage", "numeric", "unanswerable"]:
            sc = sub_all[sub_all["category"] == cat]
            summary["by_category"][cid][cat] = {
                "count": int(len(sc)),
                "faithfulness": round(float(sc["faithfulness"].mean()), 4),
                "answer_relevancy": round(float(sc["answer_relevancy"].mean()), 4),
                "context_precision": round(float(sc["context_precision"].mean()), 4),
                "context_recall": round(float(sc["context_recall"].mean()), 4),
                "abstained_rate": round(float(sc["abstained"].mean()), 4),
            }

    (OUT_DIR / "summary_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    pd.DataFrame(summary_rows_csv).to_csv(OUT_DIR / "summary_metrics.csv", index=False)

    generate_charts(summary, df_all)

    # Print crisp console table
    print("\n=== LAKSHMI TEXTILE EXPORT COMPLIANCE — RAGAS EVALUATION SUMMARY ===")
    header = f"{'Cfg':<4} {'Chunk':<8} {'Top-k':<7} {'Rerank':<7} {'Gen':<7} | {'Faith':<6} {'Rel*':<6} {'Prec*':<6} {'Rec*':<6} {'Abst':<6} | {'Lat(ms)':<8} {'$/100Q':<8} {'₹/100Q':<7}"
    print(header)
    print("-" * len(header))
    for cid in ["A", "B", "C", "D"]:
        c = summary["configs"][cid]
        print(
            f"{cid:<4} {c['chunk_size_overlap']:<8} {c['top_k']:<7} {c['reranker']:<7} {c['generator'].split()[0]:<7} | "
            f"{c['faithfulness_all']:<6.3f} {c['answer_relevancy_ans']:<6.3f} {c['context_precision_ans']:<6.3f} {c['context_recall_ans']:<6.3f} {c['abstention_acc']:<6.3f} | "
            f"{c['avg_latency_ms']:<8.1f} ${c['cost_per_100_usd']:<7.4f} ₹{c['cost_per_100_inr']:<6.2f}"
        )
    print("*Metrics marked (*) are averaged over the 36 answerable questions; Faithfulness is over all 44 questions.")
    print("Charts saved to:", CHARTS_DIR)
    return summary


if __name__ == "__main__":
    run_full_evaluation()
