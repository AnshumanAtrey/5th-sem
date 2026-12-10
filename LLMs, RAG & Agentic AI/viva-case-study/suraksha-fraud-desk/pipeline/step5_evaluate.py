"""Step 5: our own versions of the case's tables.
- Table 91.1 (ours): precision / recall / F1 per box and macro-F1, on the 1,165 old test messages.
- Table 91.2 (ours): rupees per million messages, monthly bill, p95 latency, recall on the 2026 Indian scams."""
import pandas as pd

from config.settings import LR_COST_PER_MILLION_INR, MONTHLY_MESSAGES
from src.evaluation import compare
from src.io_utils import load_json, save_table


def operations_table(usage, new_scam):
    ops = load_json("baseline_ops")
    recall = new_scam.set_index("model")["phishing_recall_all"]
    rows = [{"model": compare.BASELINE, "inr_per_million": LR_COST_PER_MILLION_INR,
             "inr_per_month": LR_COST_PER_MILLION_INR * MONTHLY_MESSAGES / 1e6,
             "p95_ms": ops["p95_ms"], "new_scam_phishing_recall": recall[compare.BASELINE],
             "explanation": "top-weighted words"}]
    for r in usage.itertuples():
        rows.append({"model": r.model, "inr_per_million": r.inr_per_million, "inr_per_month": r.inr_per_month,
                     "p95_ms": r.p95_ms, "new_scam_phishing_recall": recall.get(r.model),
                     "explanation": "free-text reason"})
    return pd.DataFrame(rows)


def main():
    test = save_table(compare.accuracy_table("test"), "ours_table_91_1_test")
    new = save_table(compare.new_scam_table(), "ours_new_scam_recall")
    usage = save_table(compare.usage_table(), "ours_llm_usage")
    ops = save_table(operations_table(usage, new), "ours_table_91_2_operations")
    for name in ("test", "new_scam"):
        compare.side_by_side(name).to_csv(f"results/tables/side_by_side_{name}.csv", index=False)
    pd.set_option("display.width", 200)
    print(test[["model", "phishing_F1", "legitimate_F1", "promotional_F1", "macro_F1", "coverage"]].round(3).to_string(index=False))
    print(new.round(3).to_string(index=False))
    print(ops.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
