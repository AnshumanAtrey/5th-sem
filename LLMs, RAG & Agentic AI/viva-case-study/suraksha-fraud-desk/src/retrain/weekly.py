"""Task 91.4c for real: retrain the baseline every week on messages the LLM labelled, and measure the risk.

Week 1 = half of the new-scam set, labelled by the LLM and added to training. Week 2 = the other half, never seen.
To show the risk of learning the LLM's mistakes, a share of week 1's phishing labels is flipped to "legitimate"
before retraining (a deliberately wrong teacher). Repeated over several random week splits because the set is small."""
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.baseline import tfidf_lr
from src.evaluation import metrics


def one_split(train, test, new, llm_labels, seed, flip_rates, new_weight):
    week1, week2 = train_test_split(new, test_size=0.5, stratify=new["label"], random_state=seed)
    before = tfidf_lr.train(train["text"], train["label"])
    rows = [{"seed": seed, "flip_rate": None, "variant": "before retrain",
             "week2_phishing_recall": metrics.recall_for(week2["label"], before.predict(list(week2["text"]))),
             "old_test_macro_F1": metrics.summary_row("", test["label"], before.predict(list(test["text"])))["macro_F1"]}]
    teacher = week1["id"].map(llm_labels)
    keep = teacher.notna()
    w1_text, w1_label = week1.loc[keep, "text"], teacher[keep]
    for flip in flip_rates:
        rng = np.random.default_rng([seed, round(flip * 1000)])  # own stream per rate: results don't depend on the grid
        labels = w1_label.copy()
        phish = labels.index[labels == "phishing"]
        flipped = rng.choice(phish, size=int(round(flip * len(phish))), replace=False) if len(phish) else []
        labels.loc[flipped] = "legitimate"
        texts = pd.concat([train["text"], w1_text])
        y = pd.concat([train["label"], labels])
        weights = np.r_[np.ones(len(train)), np.full(len(w1_text), new_weight)]
        model = tfidf_lr.train(texts, y, sample_weight=weights)
        rows.append({"seed": seed, "flip_rate": flip, "variant": f"retrained, {int(flip * 100)}% teacher mistakes",
                     "week2_phishing_recall": metrics.recall_for(week2["label"], model.predict(list(week2["text"]))),
                     "old_test_macro_F1": metrics.summary_row("", test["label"], model.predict(list(test["text"])))["macro_F1"]})
    return rows


def run(train, test, new, llm_labels, seeds=range(5), flip_rates=(0.0, 0.25, 0.5), new_weight=1.0):
    rows = [r for s in seeds for r in one_split(train, test, new, llm_labels, s, flip_rates, new_weight)]
    df = pd.DataFrame(rows)
    return (df.groupby("variant", sort=False)[["week2_phishing_recall", "old_test_macro_F1"]]
              .agg(["mean", "std"]).round(3).reset_index())
