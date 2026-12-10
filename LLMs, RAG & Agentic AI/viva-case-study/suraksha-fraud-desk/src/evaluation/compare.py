"""Gathers every model's answers for a message set and lines them up against the truth."""
import pandas as pd

from config.settings import LLM_MODELS, LLM_MODES, PREDICTIONS
from src.data import prepare
from src.evaluation import costs, metrics
from src.llm import runner

BASELINE = "TF-IDF + LR"


def llm_runs():
    return [(model, mode) for model in LLM_MODELS for mode in LLM_MODES]


def run_name(model, mode):
    return f"{model.replace('claude-', '')} {mode.replace('_', '-')}"


def predictions(set_name):
    """{name: DataFrame(id, pred)} for the baseline and every LLM run that has answers."""
    out = {BASELINE: pd.read_csv(PREDICTIONS / f"{set_name}__tfidf_lr.csv")[["id", "pred"]]}
    for model, mode in llm_runs():
        df = runner.load(set_name, model, mode)
        if len(df):
            out[run_name(model, mode)] = df.rename(columns={"label": "pred"})[["id", "pred"]]
    return out


def accuracy_table(set_name):
    truth = prepare.load(set_name)
    rows = []
    for name, pred in predictions(set_name).items():
        m = truth.merge(pred, on="id", how="left")
        row = metrics.summary_row(name, m["label"], m["pred"].fillna("no_answer"))
        row["coverage"] = m["pred"].notna().mean()  # < 1 means the LLM run is not finished
        rows.append(row)
    return pd.DataFrame(rows)


def new_scam_table():
    """Phishing recall on the new scams, split by source, plus false alarms on the normal Hinglish messages."""
    truth = prepare.load("new_scam")
    rows = []
    for name, pred in predictions("new_scam").items():
        m = truth.merge(pred, on="id", how="left").fillna({"pred": "no_answer"})
        row = {"model": name, "phishing_recall_all": metrics.recall_for(m["label"], m["pred"])}
        for src, part in m.groupby("source"):
            row[f"recall_{src}"] = metrics.recall_for(part["label"], part["pred"])
        row["false_alarm_on_normal_hinglish"] = metrics.false_alarm_rate(m["label"], m["pred"])
        row["n"] = len(m)
        rows.append(row)
    return pd.DataFrame(rows)


def usage_table():
    """Real cost and latency per LLM run, from the token counts of both sets together."""
    rows = []
    for model, mode in llm_runs():
        parts = [runner.load(s, model, mode) for s in ("test", "new_scam")]
        df = pd.concat([p for p in parts if len(p)], ignore_index=True) if any(len(p) for p in parts) else None
        if df is not None:
            rows.append({"model": run_name(model, mode), **costs.llm_usage_summary(df, model)})
    return pd.DataFrame(rows)


def side_by_side(set_name):
    """One row per message: truth, baseline answer + probability, and every LLM's answer and reason."""
    truth = prepare.load(set_name)
    lr = pd.read_csv(PREDICTIONS / f"{set_name}__tfidf_lr.csv")[["id", "pred", "p_phishing"]]
    out = truth.merge(lr.rename(columns={"pred": "lr_pred", "p_phishing": "lr_p_phishing"}), on="id")
    for model, mode in llm_runs():
        df = runner.load(set_name, model, mode)
        if len(df):
            key = run_name(model, mode)
            out = out.merge(df[["id", "label", "reason"]].rename(columns={"label": key, "reason": f"{key} reason"}),
                            on="id", how="left")
    return out
