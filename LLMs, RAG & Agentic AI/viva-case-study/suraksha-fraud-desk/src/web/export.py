"""Exports the measured results as JSON for the local website in web/.

Every number on the site comes from these files, which are built from the same predictions, LLM answers and tables
as the README. The site recomputes the cascade and the baseline's scores itself from these exports;
web/tests/parity.test.mjs checks that its numbers match Python's."""
import json
import math
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from config.settings import (CASCADE_BAND, LABELS, LR_COST_PER_MILLION_INR, MONTHLY_MESSAGES, PHISHING_SHARE,
                             PREDICTIONS, ROOT, TABLES, USD_INR)
from src.baseline import tfidf_lr
from src.case_paper import answers
from src.data import prepare
from src.evaluation import compare
from src.io_utils import load_json
from src.llm import prompts, runner
from src.retrain import weekly

WEB_DATA = ROOT / "web" / "public" / "data"

# short keys for the four Claude runs, used throughout the site
RUNS = {"hz": ("claude-haiku-5-5", "zero_shot"), "hf": ("claude-haiku-5-5", "few_shot"),
        "oz": ("claude-opus-5-5", "zero_shot"), "of": ("claude-opus-5-5", "few_shot")}

# real messages the opening replay walks through: a KYC scam both bands catch, scams only the wider band routes
# (Aadhaar, family emergency, UPI request), ordinary chat, a genuine UPI credit, a confident old scam, the customs
# scam that even the wider band misses, a contest promo and a lottery scam the baseline still knows
HERO_IDS = ["new-0005", "new-0107", "test-0002", "new-0080", "test-0551", "new-0037", "test-0328", "new-0113",
            "new-0002", "new-0014"]

RETRAIN_WEIGHTS = (1, 2, 5, 10, 20)
RETRAIN_ERRORS = tuple(round(0.05 * i, 2) for i in range(11))  # 0% to 50% in steps of 5
RETRAIN_SEEDS = range(5)


def _clean(obj):
    """JSON has no NaN: turn it into null, everywhere."""
    if isinstance(obj, float) and math.isnan(obj):
        return None
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    return obj


def _records(df):
    return _clean(df.to_dict(orient="records"))


def messages():
    """One row per test / new-scam message: truth, the baseline's answer and probabilities, every Claude answer."""
    rows = []
    for set_name in ("test", "new_scam"):
        truth = prepare.load(set_name)
        lr = pd.read_csv(PREDICTIONS / f"{set_name}__tfidf_lr.csv").set_index("id")
        llm = {key: runner.load(set_name, *run).set_index("id") for key, run in RUNS.items()}
        for r in truth.to_dict(orient="records"):
            row = {"id": r["id"], "set": set_name, "src": r["source"], "kind": r.get("fraud_type", ""),
                   "text": r["text"], "y": r["label"], "lr": lr.at[r["id"], "pred"],
                   "p": [round(float(lr.at[r["id"], f"p_{lab}"]), 7) for lab in LABELS]}
            for key, df in llm.items():
                if r["id"] in df.index:
                    row[key] = [df.at[r["id"], "label"], df.at[r["id"], "reason"]]
            rows.append(row)
    return {"labels": LABELS, "runs": {k: compare.run_name(*v) for k, v in RUNS.items()}, "rows": _clean(rows)}


def baseline_model():
    """The trained TF-IDF vocabulary, idf weights and logistic-regression weights, for the in-browser scorer."""
    pipe = tfidf_lr.load()
    vec, lr = pipe.named_steps["tfidf"], pipe.named_steps["logreg"]
    return {"classes": lr.classes_.tolist(), "terms": vec.get_feature_names_out().tolist(),
            "idf": [round(float(x), 7) for x in vec.idf_],
            "coef": [[round(float(x), 7) for x in row] for row in lr.coef_],
            "intercept": [round(float(x), 7) for x in lr.intercept_],
            "settings": {"lowercase": vec.lowercase, "ngram_range": list(vec.ngram_range),
                         "sublinear_tf": vec.sublinear_tf, "norm": vec.norm, "token_pattern": vec.token_pattern}}


def baseline_internals():
    """How the saved baseline is built, measured on it: the training matrix, every setting, the training rounds."""
    pipe = tfidf_lr.load()
    vec, lr = pipe.named_steps["tfidf"], pipe.named_steps["logreg"]
    train = prepare.load("train")
    X = vec.transform(train["text"])
    classes = lr.classes_.tolist()
    proba = lr.predict_proba(X)
    loss = -np.mean(np.log(proba[np.arange(X.shape[0]), [classes.index(y) for y in train["label"]]]))
    z = lr.decision_function(X[:200])
    soft = np.exp(z - z.max(axis=1, keepdims=True))
    e = np.exp(lr.intercept_ - lr.intercept_.max())
    terms = vec.get_feature_names_out()
    params_v, params_l = vec.get_params(), lr.get_params()
    return {"n_train": int(X.shape[0]), "label_counts": train["label"].value_counts().to_dict(),
            "vocabulary": int(X.shape[1]), "unigrams": int(sum(" " not in t for t in terms)),
            "bigrams": int(sum(" " in t for t in terms)), "nonzeros": int(X.nnz),
            "bytes_sparse": int(X.data.nbytes + X.indices.nbytes + X.indptr.nbytes), "bytes_dense": int(X.shape[0] * X.shape[1] * 8),
            "n_iter": int(lr.n_iter_[0]), "train_loss": float(loss),
            "multinomial": bool(np.allclose(soft / soft.sum(axis=1, keepdims=True), lr.predict_proba(X[:200]))),
            "default_proba": dict(zip(classes, (e / e.sum()).round(4).tolist())),
            "vectorizer": {k: params_v[k] for k in ("lowercase", "token_pattern", "ngram_range", "min_df", "sublinear_tf", "smooth_idf", "norm")},
            "logreg": {k: params_l[k] for k in ("penalty", "C", "solver", "max_iter", "tol", "class_weight", "fit_intercept")}}


def summary():
    usage = compare.usage_table()
    usage["key"] = [next(k for k, v in RUNS.items() if compare.run_name(*v) == m) for m in usage["model"]]
    table = lambda name: pd.read_csv(TABLES / f"{name}.csv", keep_default_na=False, na_values=[""])
    return _clean({
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "settings": {"usd_inr": USD_INR, "monthly_messages": MONTHLY_MESSAGES, "phishing_share": PHISHING_SHARE,
                     "lr_inr_per_million": LR_COST_PER_MILLION_INR, "case_band": list(CASCADE_BAND),
                     "labels": LABELS},
        "case": {"table_91_1": answers.TABLE_91_1, "f1_table": _records(answers.f1_table()),
                 "costs": {**answers.cost_answers(), "cascade_band": list(CASCADE_BAND)},
                 "cost_per_million": answers.COST_PER_MILLION, "cascade_share": answers.CASCADE_SHARE,
                 "latency_p95_ms": answers.LATENCY_P95_MS, "new_scam_recall": answers.NEW_SCAM_RECALL,
                 "training_messages": answers.TRAINING_MESSAGES},
        "accuracy_test": _records(compare.accuracy_table("test")),
        "new_scam": _records(compare.new_scam_table()),
        "usage": _records(usage),
        "operations": _records(table("ours_table_91_2_operations")),
        "cascade_sweep": _records(table("ours_cascade_sweep")),
        "retrain": _records(table("ours_weekly_retrain")),
        "data_summary": _records(table("data_summary")),
        "top_words": _records(table("baseline_top_words")),
        "baseline_ops": load_json("baseline_ops"),
        "baseline_internals": baseline_internals(),
        "baseline_alternatives": _records(table("ours_baseline_alternatives")),
        "prompt": {"definitions": prompts.DEFINITIONS, "schema": prompts.SCHEMA,
                   "example_user_message": prompts.user_message("Your KYC is pending. Update now: example.in")},
        "hero_ids": HERO_IDS,
    })


def retrain_grid(teacher="hf"):
    """Week-2 recall and old-SMS macro-F1 for every (teacher error rate, new-message weight) pair, 5 week splits each."""
    train, test, new = (prepare.load(s) for s in ("train", "test", "new_scam"))
    llm = runner.load("new_scam", *RUNS[teacher])
    labels = dict(zip(llm["id"], llm["label"]))
    rows = [{**r, "weight": w} for w in RETRAIN_WEIGHTS for seed in RETRAIN_SEEDS
            for r in weekly.one_split(train, test, new, labels, seed, RETRAIN_ERRORS, w)]
    df = pd.DataFrame(rows)
    before = df[df["flip_rate"].isna()].drop_duplicates("seed")
    cells = (df[df["flip_rate"].notna()].groupby(["weight", "flip_rate"])[["week2_phishing_recall", "old_test_macro_F1"]]
             .agg(["mean", "std"]).reset_index())
    cells.columns = ["weight", "error_rate", "recall_mean", "recall_std", "f1_mean", "f1_std"]
    return _clean({"teacher": compare.run_name(*RUNS[teacher]), "seeds": len(RETRAIN_SEEDS),
                   "weights": list(RETRAIN_WEIGHTS), "error_rates": list(RETRAIN_ERRORS),
                   "before": {"recall_mean": before["week2_phishing_recall"].mean(),
                              "recall_std": before["week2_phishing_recall"].std(),
                              "f1_mean": before["old_test_macro_F1"].mean()},
                   "cells": cells.round(4).to_dict(orient="records")})


def write_all(include_retrain=True):
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    parts = {"messages": messages(), "baseline_model": baseline_model(), "summary": summary()}
    if include_retrain:
        parts["retrain_grid"] = retrain_grid()
    sizes = {}
    for name, obj in parts.items():
        path = WEB_DATA / f"{name}.json"
        path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
        sizes[name] = path.stat().st_size
    return sizes
