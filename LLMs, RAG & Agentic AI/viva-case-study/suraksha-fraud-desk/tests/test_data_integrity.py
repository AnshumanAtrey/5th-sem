"""No message may appear in two sets (that would leak answers into the exam). Needs step 2 to have run."""
import pytest

from config.settings import LABELS
from src.data import prepare

pytestmark = pytest.mark.skipif(not prepare.SETS["train"].exists(), reason="run pipeline step 2 first")


def keys(name):
    return set(prepare.load(name)["text"].map(prepare.norm))


def test_sets_do_not_overlap():
    train, test, new = keys("train"), keys("test"), keys("new_scam")
    assert not train & test
    assert not train & new
    assert not test & new


def test_labels_are_the_case_boxes():
    for name in prepare.SETS:
        assert set(prepare.load(name)["label"]) <= set(LABELS)


def test_ids_are_unique():
    for name in prepare.SETS:
        assert prepare.load(name)["id"].is_unique
