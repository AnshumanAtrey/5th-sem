"""Accuracy metrics. Precision = of the messages put in a box, how many belonged there. Recall = of the messages that
belong in a box, how many got there. F1 = their harmonic mean. Macro-F1 = the plain average of the three F1s."""
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

from config.settings import LABELS


def f1_from_pr(p, r):
    return 0.0 if p + r == 0 else 2 * p * r / (p + r)


def per_class(y_true, y_pred):
    """A missing answer (refusal / API error) is kept as its own value, so it counts as a miss for the true box."""
    y_pred = [p if p in LABELS else "no_answer" for p in y_pred]
    p, r, f, s = precision_recall_fscore_support(list(y_true), y_pred, labels=LABELS, zero_division=0)
    return pd.DataFrame({"label": LABELS, "precision": p, "recall": r, "f1": f, "support": s})


def summary_row(name, y_true, y_pred):
    pc = per_class(y_true, y_pred).set_index("label")
    y_pred = [p if p in LABELS else "no_answer" for p in y_pred]
    row = {"model": name}
    for lab in LABELS:
        row[f"{lab}_P"] = pc.at[lab, "precision"]
        row[f"{lab}_R"] = pc.at[lab, "recall"]
        row[f"{lab}_F1"] = pc.at[lab, "f1"]
    row["macro_F1"] = pc["f1"].mean()
    row["accuracy"] = accuracy_score(list(y_true), y_pred)
    row["no_answer"] = sum(p == "no_answer" for p in y_pred)
    row["n"] = len(y_pred)
    return row


def confusion(y_true, y_pred):
    cols = LABELS + ["no_answer"]
    y_pred = [p if p in LABELS else "no_answer" for p in y_pred]
    m = confusion_matrix(list(y_true), y_pred, labels=cols)
    return pd.DataFrame(m, index=[f"true_{c}" for c in cols], columns=[f"pred_{c}" for c in cols]).iloc[:len(LABELS)]


def recall_for(y_true, y_pred, label="phishing"):
    pairs = [(t, p) for t, p in zip(y_true, y_pred) if t == label]
    return sum(t == p for t, p in pairs) / len(pairs) if pairs else float("nan")


def false_alarm_rate(y_true, y_pred, label="phishing"):
    """Of the messages that are NOT this box, the share wrongly put in it."""
    pairs = [(t, p) for t, p in zip(y_true, y_pred) if t != label]
    return sum(p == label for _, p in pairs) / len(pairs) if pairs else float("nan")
