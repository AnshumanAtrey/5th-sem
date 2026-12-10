"""Metric helpers and the cascade router on tiny hand-made inputs."""
import pandas as pd
import pytest
from sklearn.metrics import f1_score

from src.cascade import router
from src.evaluation import costs, metrics


def test_f1_from_pr_matches_sklearn():
    y_true = ["phishing"] * 4 + ["legitimate"] * 6
    y_pred = ["phishing", "phishing", "phishing", "legitimate", "phishing"] + ["legitimate"] * 5
    pc = metrics.per_class(y_true, y_pred).set_index("label")
    p, r = pc.at["phishing", "precision"], pc.at["phishing", "recall"]
    assert metrics.f1_from_pr(p, r) == pytest.approx(f1_score(y_true, y_pred, pos_label="phishing", average="binary"))


def test_missing_answer_counts_as_miss():
    row = metrics.summary_row("x", ["phishing", "phishing"], ["phishing", None])
    assert row["phishing_R"] == 0.5 and row["no_answer"] == 1


def test_false_alarm_rate():
    assert metrics.false_alarm_rate(["legitimate", "legitimate", "phishing"], ["phishing", "legitimate", "phishing"]) == 0.5


def test_router_only_sends_the_band_to_the_llm():
    lr = pd.DataFrame({"id": ["a", "b", "c"], "pred": ["legitimate", "legitimate", "phishing"],
                       "p_phishing": [0.05, 0.5, 0.95]})
    out = router.route(lr, {"a": "phishing", "b": "phishing", "c": "legitimate"}, (0.2, 0.8)).set_index("id")
    assert list(out["routed"]) == [False, True, False]
    assert out.at["a", "final"] == "legitimate"   # confidently wrong baseline: the LLM is never asked
    assert out.at["b", "final"] == "phishing"     # unsure: the LLM decides
    assert out.at["c", "final"] == "phishing"


def test_cache_reads_are_billed_cheaper():
    full = costs.llm_cost_usd(1_000_000, 0, "claude-opus-5-5")
    cached = costs.llm_cost_usd(0, 0, "claude-opus-5-5", cache_read_tokens=1_000_000)
    assert full == pytest.approx(4.0) and cached == pytest.approx(0.20)
