"""Machine A from the case: TF-IDF features + logistic regression.

TF-IDF turns each SMS into word / word-pair scores (common words count little, rare telling words count a lot).
Logistic regression learns one weight per word per box and turns the summed weights into probabilities."""
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from config.settings import LABELS, MODELS_DIR, SEED

MODEL_PATH = MODELS_DIR / "tfidf_logreg.joblib"


def build():
    """Plain one-day baseline: library defaults, word 1-2 grams, no tuning on the test set."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("logreg", LogisticRegression(max_iter=2000, random_state=SEED)),
    ])


def train(texts, labels, sample_weight=None):
    pipe = build()
    pipe.fit(list(texts), list(labels), logreg__sample_weight=sample_weight)
    return pipe


def save(pipe, path=MODEL_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, path)


def load(path=MODEL_PATH):
    return joblib.load(path)


def predict(pipe, texts):
    """One row per message: the predicted box and the probability of each box."""
    proba = pipe.predict_proba(list(texts))
    classes = list(pipe.classes_)
    out = pd.DataFrame({f"p_{lab}": proba[:, classes.index(lab)] for lab in LABELS})
    out.insert(0, "pred", [classes[i] for i in proba.argmax(axis=1)])
    return out


def top_words(pipe, n=12):
    """The case's 'explanation available' row for the baseline: the highest-weighted words per box."""
    vocab = np.array(pipe.named_steps["tfidf"].get_feature_names_out())
    coef = pipe.named_steps["logreg"].coef_
    classes = list(pipe.named_steps["logreg"].classes_)
    rows = []
    for lab in LABELS:
        w = coef[classes.index(lab)]
        for rank, j in enumerate(np.argsort(w)[::-1][:n], start=1):
            rows.append({"label": lab, "rank": rank, "ngram": vocab[j], "weight": round(float(w[j]), 3)})
    return pd.DataFrame(rows)


def explain(pipe, text, n=5):
    """Which words pushed this one message towards its predicted box."""
    x = pipe.named_steps["tfidf"].transform([text])
    classes = list(pipe.named_steps["logreg"].classes_)
    pred = pipe.predict([text])[0]
    contrib = x.multiply(pipe.named_steps["logreg"].coef_[classes.index(pred)]).toarray()[0]
    vocab = pipe.named_steps["tfidf"].get_feature_names_out()
    idx = [j for j in np.argsort(contrib)[::-1][:n] if contrib[j] > 0]
    return pred, [(vocab[j], round(float(contrib[j]), 3)) for j in idx]


def latency_per_message(pipe, texts):
    """Seconds per message when each SMS is scored on its own, like a live request (not one big batch)."""
    pipe.predict_proba([texts[0]])  # warm-up
    out = []
    for t in texts:
        t0 = time.perf_counter()
        pipe.predict_proba([t])
        out.append(time.perf_counter() - t0)
    return out
