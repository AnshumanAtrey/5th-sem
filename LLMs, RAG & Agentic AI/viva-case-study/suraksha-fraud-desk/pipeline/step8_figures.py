"""Step 8: the deck charts, drawn from the saved result tables (no recomputation)."""
import pandas as pd

from config.settings import TABLES
from src.viz import figures


def main():
    test = pd.read_csv(TABLES / "ours_table_91_1_test.csv")
    new = pd.read_csv(TABLES / "ours_new_scam_recall.csv")
    ops = pd.read_csv(TABLES / "ours_table_91_2_operations.csv")
    cascade = pd.read_csv(TABLES / "ours_cascade_sweep.csv")

    out = [figures.bars(test["model"], test["macro_F1"], "Old SMS (2011-era, 1,165 messages): macro-F1",
                        "macro-F1", "01_macro_f1_old_test"),
           figures.bars(new["model"], new["phishing_recall_all"],
                        "New 2026 Indian scams (91): share caught", "phishing recall", "02_new_scam_recall",
                        fmt="{:.0%}")]

    # the five options the recommendation weighs; label offsets placed by hand so no two labels collide
    o = ops.set_index("model")
    def casc(band):
        rows = cascade[(cascade["llm"] == "haiku-5-5 few-shot") & (cascade["band"] == band)].set_index("set")
        return rows.at["test", "inr_per_month"], rows.at["new_scam", "phishing_recall"]
    points = [("TF-IDF + LR alone", o.at["TF-IDF + LR", "inr_per_month"], o.at["TF-IDF + LR", "new_scam_phishing_recall"], (10, -4)),
              ("case's cascade 0.2-0.8 + Haiku", *casc("0.2-0.8"), (10, -10)),
              ("wider cascade 0.05-0.8 + Haiku", *casc("0.05-0.8"), (-60, -38)),
              ("Haiku 5.5 few-shot alone", o.at["haiku-5-5 few-shot", "inr_per_month"], o.at["haiku-5-5 few-shot", "new_scam_phishing_recall"], (-40, 12)),
              ("Opus 5.5 few-shot alone", o.at["opus-5-5 few-shot", "inr_per_month"], o.at["opus-5-5 few-shot", "new_scam_phishing_recall"], (-150, -36))]
    out.append(figures.cost_vs_accuracy(points, "Monthly bill vs share of new 2026 scams caught",
                                        "03_cost_vs_new_scam_recall"))
    for p in out:
        print("  wrote", p.name)


if __name__ == "__main__":
    main()
