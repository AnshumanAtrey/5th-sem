"""Step 7: the weekly retrain loop (Task 91.4c): the LLM labels week 1's new messages, the baseline retrains on them,
and we score it on week 2. Then the same with some of the LLM's labels deliberately wrong, to show the risk."""
import argparse

import pandas as pd

from config.settings import LLM_MODELS
from src.data import prepare
from src.io_utils import save_table
from src.llm import runner
from src.retrain import weekly


def main(teacher="claude-haiku-5-5", mode="few_shot"):
    llm = runner.load("new_scam", teacher, mode)
    labels = dict(zip(llm["id"], llm["label"]))
    sets = prepare.load("train"), prepare.load("test"), prepare.load("new_scam")
    parts = []
    for w in (1.0, 10.0):  # weight 1 = new messages count like old ones; 10 = they outweigh 4,660 old messages
        part = weekly.run(*sets, labels, new_weight=w)
        part.columns = [" ".join(c).strip() for c in part.columns]
        parts.append(part.assign(new_weight=w) if w == 1.0 else part[part["variant"] != "before retrain"].assign(new_weight=w))
    table = pd.concat(parts, ignore_index=True)
    save_table(table.assign(teacher=f"{teacher} {mode}"), "ours_weekly_retrain")
    print(table.to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--teacher", default="claude-haiku-5-5", choices=list(LLM_MODELS))
    ap.add_argument("--mode", default="few_shot")
    a = ap.parse_args()
    main(a.teacher, a.mode)
