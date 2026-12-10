"""Saving results: every table goes out as CSV (for code) and Markdown (for the deck and README)."""
import json

from config.settings import TABLES


def save_table(df, name, digits=3):
    TABLES.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLES / f"{name}.csv", index=False)
    (TABLES / f"{name}.md").write_text(df.round(digits).to_markdown(index=False) + "\n")
    return df


def save_json(obj, name):
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / f"{name}.json").write_text(json.dumps(obj, indent=2, default=str) + "\n")
    return obj


def load_json(name):
    return json.loads((TABLES / f"{name}.json").read_text())
