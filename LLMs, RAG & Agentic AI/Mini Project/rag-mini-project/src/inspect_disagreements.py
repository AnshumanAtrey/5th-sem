"""Helper to inspect automated RAGAS vs human judgement disagreement candidates."""
import json
from pathlib import Path

rows = json.loads(Path("outputs/scored_results_detailed.json").read_text(encoding="utf-8"))

print("=== Potential RAGAS False Positives / False Negatives ===")
for r in rows:
    cat = r["category"]
    f, ar, cp, cr = r["faithfulness"], r["answer_relevancy"], r["context_precision"], r["context_recall"]
    # 1) Unanswerable abstained correctly, but penalized heavily by RAGAS AR/CP/CR
    if cat == "unanswerable" and r["abstained"]:
        print(f"[FN-Abstain] {r['question_id']} ({r['config']}): F={f:.2f} AR={ar:.2f} CP={cp:.2f} CR={cr:.2f}")
    # 2) Unanswerable NOT abstained, yet RAGAS Faithfulness = 1.0 or AR > 0.50!
    elif cat == "unanswerable" and not r["abstained"] and (f >= 0.85 or ar >= 0.50):
        print(f"[FP-WrongJurisdiction] {r['question_id']} ({r['config']}): F={f:.2f} AR={ar:.2f} | {r['generated_answer'][:100]}")
    # 3) Numeric calculation: D calculated right answer, check F/AR vs C
    elif r["question_id"] in ("Q27", "Q28") and r["config"] in ("C", "D"):
        print(f"[Numeric] {r['question_id']} ({r['config']}): F={f:.2f} AR={ar:.2f} CR={cr:.2f} | {r['generated_answer'][:120]}")
    # 4) Low CP despite high F and AR (background context noise)
    elif cat != "unanswerable" and cp <= 0.60 and f >= 0.90:
        print(f"[LowCP-HighF] {r['question_id']} ({r['config']}): F={f:.2f} AR={ar:.2f} CP={cp:.2f} CR={cr:.2f}")
