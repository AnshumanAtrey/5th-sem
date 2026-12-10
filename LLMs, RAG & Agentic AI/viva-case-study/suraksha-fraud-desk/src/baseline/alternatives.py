"""Could a different TF-IDF / logistic-regression setup have done better from day one?

Every variant is fitted on the training set only (hyperparameters by 5-fold cross-validation on train, never on the
test set), then scored on the old test set and on the 2026 messages, alone and inside the case's 0.2-0.8 cascade with
Claude Haiku 5.5 few-shot answering the routed messages. The first row is the shipped baseline, so it must reproduce
the main results table (tests/test_baseline_alternatives.py checks that)."""
import re

import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.multiclass import OneVsRestClassifier
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import FunctionTransformer
from sklearn.svm import LinearSVC

from config.settings import CASCADE_BAND, LABELS, SEED

LINK = re.compile(r"https?://|www\.|\b[a-z0-9-]+\.(com|in|net|org|co|live|app|info|xyz|me|ly|link|online|site|top|biz|uk)\b", re.I)
PHONE = re.compile(r"\d{7,}")
MONEY = re.compile(r"₹|£|\$|\brs\.?\s?\d|\binr\b|\brupees?\b", re.I)


def _flags(texts):
    """Three yes/no features a scam carries in any language: a link, a long number, an amount of money."""
    return sp.csr_matrix([[bool(LINK.search(t)), bool(PHONE.search(t)), bool(MONEY.search(t))] for t in texts], dtype=float)


def _word():
    return TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=2, sublinear_tf=True)


def _char():
    return TfidfVectorizer(lowercase=True, analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)


def _lr(**kw):
    return LogisticRegression(max_iter=5000, random_state=SEED, **kw)


def _cv(pipe, grid):
    return GridSearchCV(pipe, grid, scoring="f1_macro", cv=StratifiedKFold(5, shuffle=True, random_state=SEED), n_jobs=-1)


def variants():
    return {
        "Ours: word 1-2 grams, softmax LR, L2, C=1": Pipeline([("v", _word()), ("m", _lr())]),
        "One-vs-rest instead of softmax": Pipeline([("v", _word()), ("m", OneVsRestClassifier(_lr()))]),
        "C chosen by cross-validation": _cv(Pipeline([("v", _word()), ("m", _lr())]), {"m__C": [0.3, 1, 3, 10, 30, 100]}),
        "L1 penalty, C by cross-validation": _cv(Pipeline([("v", _word()), ("m", _lr(penalty="l1", solver="saga", tol=1e-3))]),
                                                 {"m__C": [1, 10, 100]}),
        "Balanced class weights": Pipeline([("v", _word()), ("m", _lr(class_weight="balanced"))]),
        "Class weights and C by cross-validation": _cv(Pipeline([("v", _word()), ("m", _lr())]),
                                                       {"m__class_weight": [None, "balanced"], "m__C": [0.3, 1, 3, 10, 30, 100]}),
        "Character 2-5 grams instead of words": Pipeline([("v", _char()), ("m", _lr())]),
        "Words + characters": Pipeline([("v", FeatureUnion([("w", _word()), ("c", _char())])), ("m", _lr())]),
        "Words + link, number and money flags": Pipeline([("v", FeatureUnion([("w", _word()), ("f", FunctionTransformer(_flags))])),
                                                          ("m", _lr())]),
        "Complement naive Bayes (not LR)": Pipeline([("v", _word()), ("m", ComplementNB())]),
        "Linear SVM (not LR, no probabilities)": Pipeline([("v", _word()), ("m", LinearSVC(random_state=SEED))]),
    }


def run(train, test, new, llm_new, llm_test, band=CASCADE_BAND):
    """llm_new / llm_test: {id: label} from the LLM that answers the routed messages."""
    lo, hi = band
    scam = new["label"].eq("phishing").to_numpy()
    rows = []
    for name, model in variants().items():
        model.fit(train["text"], train["label"])
        pt, pn = model.predict(test["text"]), model.predict(new["text"])
        if isinstance(model, GridSearchCV):
            name += " (" + ", ".join(f"{k.split('__')[1]}={v}" for k, v in model.best_params_.items()) + ")"
        row = {"variant": name,
               "old_macro_F1": f1_score(test["label"], pt, labels=LABELS, average="macro"),
               "old_phishing_P": precision_score(test["label"], pt, labels=["phishing"], average="macro", zero_division=0),
               "old_phishing_R": recall_score(test["label"], pt, labels=["phishing"], average="macro", zero_division=0),
               "new_caught": int((pn[scam] == "phishing").sum()), "new_scams": int(scam.sum()),
               "new_false_alarms": int((pn[~scam] == "phishing").sum()), "new_normal": int((~scam).sum())}
        if hasattr(model, "predict_proba"):
            k = list(model.classes_).index("phishing")
            pp_new, pp_test = model.predict_proba(new["text"])[:, k], model.predict_proba(test["text"])[:, k]
            in_new, in_test = (pp_new >= lo) & (pp_new <= hi), (pp_test >= lo) & (pp_test <= hi)
            fin_new = np.where(in_new, new["id"].map(llm_new).to_numpy(), pn)
            fin_test = np.where(in_test, test["id"].map(llm_test).to_numpy(), pt)
            row.update({"new_below_band": int((pp_new[scam] < lo).sum()),
                        "cascade_caught": int((fin_new[scam] == "phishing").sum()),
                        "cascade_share_to_llm": float(in_test.mean()),
                        "cascade_old_macro_F1": f1_score(test["label"], fin_test, labels=LABELS, average="macro")})
        rows.append(row)
    return pd.DataFrame(rows)
