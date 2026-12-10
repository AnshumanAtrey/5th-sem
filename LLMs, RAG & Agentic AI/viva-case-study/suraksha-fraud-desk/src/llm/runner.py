"""Runs one (model, prompt mode) over one message set, in parallel, saving every answer to a JSONL file as it lands.
A re-run skips messages that already have an answer and retries the ones that errored, so nothing is paid twice."""
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd

from config.settings import LLM_RAW, LLM_WORKERS
from src.llm.client import QuotaExhausted, classify
from src.llm.prompts import SCHEMA, user_message


def output_path(set_name, model, mode):
    return LLM_RAW / f"{set_name}__{model}__{mode}.jsonl"


def load(set_name, model, mode):
    path = output_path(set_name, model, mode)
    if not path.exists():
        return pd.DataFrame(columns=["id", "label", "reason", "error", "input_tokens", "output_tokens", "latency_s"])
    df = pd.DataFrame([json.loads(line) for line in path.read_text().splitlines() if line.strip()])
    return df.drop_duplicates("id", keep="last").reset_index(drop=True)


def run(df, set_name, model, mode, system, workers=LLM_WORKERS, limit=None):
    path = output_path(set_name, model, mode)
    path.parent.mkdir(parents=True, exist_ok=True)
    done = load(set_name, model, mode)
    answered = set(done.loc[done["error"].isna(), "id"]) if len(done) else set()
    todo = df[~df["id"].isin(answered)]
    if limit is not None:
        todo = todo.head(limit)
    if todo.empty:
        return load(set_name, model, mode)

    lock = threading.Lock()
    stop = threading.Event()

    def one(row):
        if stop.is_set():
            return None
        try:
            res = classify(model, system, user_message(row.text), SCHEMA)
        except QuotaExhausted:
            stop.set()
            raise
        except RuntimeError as e:
            res = {"label": None, "reason": None, "error": str(e)[:300], "input_tokens": 0, "output_tokens": 0,
                   "cache_write_tokens": 0, "cache_read_tokens": 0, "latency_s": None}
        rec = {"id": row.id, "set": set_name, "model": model, "mode": mode, **res}
        with lock, path.open("a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    rows = list(todo.itertuples())
    one(rows[0])  # first call alone writes the prompt cache, so the parallel calls read it instead of each writing
    finished = 1
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one, row) for row in rows[1:]]
        for fut in as_completed(futures):
            fut.result()  # re-raises QuotaExhausted so the step stops loudly
            finished += 1
            if finished % 100 == 0 or finished == len(rows):
                print(f"    {set_name} / {model} / {mode}: {finished}/{len(rows)}", flush=True)
    return load(set_name, model, mode)
