"""The alternatives table must start from the shipped baseline: its first row reproduces the main results."""
import pandas as pd
import pytest
from sklearn.metrics import f1_score

from config.settings import LABELS, PREDICTIONS, TABLES
from src.data import prepare


def test_first_row_is_the_shipped_baseline():
    path = TABLES / "ours_baseline_alternatives.csv"
    if not path.exists():
        pytest.skip("run python3.12 -m pipeline.step6_cascade first")
    alt = pd.read_csv(path)
    merged = prepare.load("test").merge(pd.read_csv(PREDICTIONS / "test__tfidf_lr.csv"), on="id")
    assert alt.loc[0, "variant"].startswith("Ours")
    assert alt.loc[0, "old_macro_F1"] == pytest.approx(f1_score(merged["label"], merged["pred"], labels=LABELS, average="macro"), abs=1e-9)
