"""The case's own maths (Tasks 91.2, 91.3, 91.4b), straight from Tables 91.1 and 91.2 of the problem statement."""
import pandas as pd

from config.settings import CASCADE_BAND, LABELS, MONTHLY_MESSAGES, PHISHING_SHARE
from src.evaluation.metrics import f1_from_pr

# Table 91.1: (precision, recall) per box, on the 3,000-message test set
TABLE_91_1 = {
    "TF-IDF + logistic regression": {"phishing": (0.94, 0.90), "legitimate": (0.96, 0.98), "promotional": (0.91, 0.92)},
    "LLM zero-shot": {"phishing": (0.88, 0.95), "legitimate": (0.97, 0.91), "promotional": (0.85, 0.86)},
    "LLM few-shot": {"phishing": (0.93, 0.96), "legitimate": (0.97, 0.96), "promotional": (0.90, 0.91)},
}
# Table 91.2: rupees per 1 million messages
COST_PER_MILLION = {"TF-IDF + logistic regression": 150, "LLM few-shot": 46_000}
CASCADE_SHARE = 0.12  # share of traffic whose phishing probability falls inside the band (given in Task 91.4b)
# also given in the case: p95 latency (Table 91.2), recall on the new Hinglish KYC scam (Task 91.4a), training labels
LATENCY_P95_MS = {"TF-IDF + logistic regression": 4, "LLM few-shot": 1400}
NEW_SCAM_RECALL = {"TF-IDF + logistic regression": 0.55, "LLM few-shot": 0.89}
TRAINING_MESSAGES = 40_000


def f1_table():
    """Task 91.2: F1 per box and macro-F1 per model, ranked."""
    rows = []
    for model, boxes in TABLE_91_1.items():
        row = {"model": model}
        for lab in LABELS:
            row[f"{lab}_F1"] = f1_from_pr(*boxes[lab])
        row["macro_F1"] = sum(row[f"{lab}_F1"] for lab in LABELS) / len(LABELS)
        rows.append(row)
    df = pd.DataFrame(rows).sort_values("macro_F1", ascending=False).reset_index(drop=True)
    df.insert(0, "rank", range(1, len(df) + 1))
    return df


def cost_answers():
    """Task 91.3 (a, b, c) and 91.4b."""
    lr, llm = COST_PER_MILLION["TF-IDF + logistic regression"], COST_PER_MILLION["LLM few-shot"]
    millions = MONTHLY_MESSAGES / 1e6
    monthly_lr, monthly_llm = lr * millions, llm * millions
    phishing_per_month = MONTHLY_MESSAGES * PHISHING_SHARE
    recall_lr = TABLE_91_1["TF-IDF + logistic regression"]["phishing"][1]
    recall_llm = TABLE_91_1["LLM few-shot"]["phishing"][1]
    extra_caught = phishing_per_month * (recall_llm - recall_lr)
    cascade = monthly_lr + CASCADE_SHARE * MONTHLY_MESSAGES / 1e6 * llm
    return {
        "monthly_cost_lr_inr": monthly_lr,
        "monthly_cost_llm_inr": monthly_llm,
        "phishing_messages_per_month": phishing_per_month,
        "extra_phishing_caught_per_month": extra_caught,
        "extra_cost_per_extra_catch_inr": (monthly_llm - monthly_lr) / extra_caught,
        "cascade_band": CASCADE_BAND,
        "cascade_share_to_llm": CASCADE_SHARE,
        "monthly_cost_cascade_inr": cascade,
        "cascade_saving_vs_llm": 1 - cascade / monthly_llm,
    }
