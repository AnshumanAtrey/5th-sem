"""The case's maths, checked against hand-worked numbers."""
import pytest

from src.case_paper import answers


def test_f1_table_matches_hand_calculation():
    df = answers.f1_table().set_index("model")
    assert df.at["LLM few-shot", "macro_F1"] == pytest.approx(0.9383, abs=1e-4)
    assert df.at["TF-IDF + logistic regression", "macro_F1"] == pytest.approx(0.9348, abs=1e-4)
    assert df.at["LLM zero-shot", "macro_F1"] == pytest.approx(0.9026, abs=1e-4)
    assert df.at["TF-IDF + logistic regression", "phishing_F1"] == pytest.approx(0.9196, abs=1e-4)
    assert list(df.index) == ["LLM few-shot", "TF-IDF + logistic regression", "LLM zero-shot"]  # ranked


def test_cost_answers():
    c = answers.cost_answers()
    assert c["monthly_cost_lr_inr"] == 300
    assert c["monthly_cost_llm_inr"] == 92_000
    assert c["extra_phishing_caught_per_month"] == pytest.approx(24_000)
    assert c["extra_cost_per_extra_catch_inr"] == pytest.approx(91_700 / 24_000)
    assert c["monthly_cost_cascade_inr"] == pytest.approx(11_340)
