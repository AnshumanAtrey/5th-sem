"""Step 3: train TF-IDF + logistic regression on the train set, score test and new_scam, measure its speed."""
import numpy as np

from config.settings import PREDICTIONS
from src.baseline import tfidf_lr
from src.data import prepare
from src.io_utils import save_json, save_table

LATENCY_SAMPLE = 500


def main():
    train = prepare.load("train")
    pipe = tfidf_lr.train(train["text"], train["label"])
    tfidf_lr.save(pipe)

    PREDICTIONS.mkdir(parents=True, exist_ok=True)
    for name in ("test", "new_scam"):
        df = prepare.load(name)
        pred = tfidf_lr.predict(pipe, df["text"])
        pred.insert(0, "id", df["id"])
        pred.to_csv(PREDICTIONS / f"{name}__tfidf_lr.csv", index=False)

    save_table(tfidf_lr.top_words(pipe), "baseline_top_words")

    test = prepare.load("test")
    lat = np.array(tfidf_lr.latency_per_message(pipe, list(test["text"].head(LATENCY_SAMPLE))))
    ops = {"latency_sample": len(lat), "p50_ms": float(np.percentile(lat, 50) * 1000),
           "p95_ms": float(np.percentile(lat, 95) * 1000),
           "cpu_seconds_per_million_one_core": float(lat.mean() * 1e6),
           "vocabulary_size": len(pipe.named_steps["tfidf"].vocabulary_)}
    save_json(ops, "baseline_ops")
    print({k: round(v, 3) if isinstance(v, float) else v for k, v in ops.items()})


if __name__ == "__main__":
    main()
