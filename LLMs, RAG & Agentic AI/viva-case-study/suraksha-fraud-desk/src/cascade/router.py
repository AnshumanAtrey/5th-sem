"""Task 91.4b for real: the baseline scores every message; only messages whose phishing probability falls inside the
band go to the LLM. Everything else keeps the baseline's answer."""
import pandas as pd

from config.settings import LR_COST_PER_MILLION_INR, MONTHLY_MESSAGES
from src.evaluation import metrics


def route(lr_pred, llm_labels, band):
    """lr_pred: id, pred, p_phishing. llm_labels: {id: label}. Returns id, final, routed."""
    lo, hi = band
    routed = lr_pred["p_phishing"].between(lo, hi)
    final = [llm_labels.get(i) if r else p for i, p, r in zip(lr_pred["id"], lr_pred["pred"], routed)]
    return pd.DataFrame({"id": lr_pred["id"], "final": final, "routed": routed})


def present_macro_f1(y_true, y_pred):
    """Macro-F1 over the boxes that occur in the truth (the new-scam set has no promotional messages)."""
    pc = metrics.per_class(y_true, y_pred)
    return pc.loc[pc["support"] > 0, "f1"].mean()


def evaluate(truth, lr_pred, llm_labels, band, llm_inr_per_million):
    """truth: id, label. Cost = baseline on every message + LLM on the routed share."""
    r = route(lr_pred, llm_labels, band).merge(truth[["id", "label"]], on="id")
    share = r["routed"].mean()
    per_million = LR_COST_PER_MILLION_INR + share * llm_inr_per_million
    return {"band": f"{band[0]:g}-{band[1]:g}", "share_to_llm": share,
            "macro_F1": present_macro_f1(r["label"], r["final"]),
            "phishing_recall": metrics.recall_for(r["label"], r["final"]),
            "inr_per_million": per_million, "inr_per_month": per_million * MONTHLY_MESSAGES / 1e6}


def sweep(truth, lr_pred, llm_labels, llm_inr_per_million, bands):
    return pd.DataFrame([evaluate(truth, lr_pred, llm_labels, b, llm_inr_per_million) for b in bands])
