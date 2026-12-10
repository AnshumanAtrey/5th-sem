"""Two prompt versions on dev, per model. Each prompt is scored only on the dev messages that are not its own
few-shot examples (a few-shot prompt scores 100% on its examples, which would flatter it), and on the same messages
for both versions, so "fixed" and "broken" compare like with like. Run metrics.py --split dev for each model first.
Older versions' dev runs live in outputs/archive/dev_<version>/; "current" is the latest dev run.

  python compare_versions.py                 # v1.0 -> current
  python compare_versions.py v1.0 v1.1
"""
import csv, json, sys
from collections import defaultdict
from common import ROOT
from prompts import PROMPT_NAMES, K

OWN_EXAMPLES = {"few_shot_k3": K[3], "few_shot_k5": K[5], "few_shot_k8": K[8], "few_shot_cot_k5": K[5]}
MODEL_DIRS = {"claude-haiku-4-5": ROOT / "outputs", "claude-haiku-5-5": ROOT / "outputs" / "extension_haiku-5-5"}
OLD, NEW = (sys.argv[1:] + ["v1.0", "current"][len(sys.argv[1:]):])[:2]
RUNS = {m: tuple(d if v == "current" else d / "archive" / f"dev_{v}" for v in (OLD, NEW)) for m, d in MODEL_DIRS.items()}


def cells(folder):
    """(prompt, id, field) -> correct, leaving out each prompt's own examples."""
    rows = csv.DictReader((folder / "metrics" / "per_message_dev.csv").open())
    return {(r["prompt"], r["id"], r["field"]): float(r["correct"]) >= 1
            for r in rows if r["id"] not in OWN_EXAMPLES.get(r["prompt"], ())}


def fenced(folder):
    rows = [json.loads(l) for f in (folder / "raw").glob("*/dev_run1.jsonl") for l in f.read_text().splitlines() if l]
    return sum(r["response"].lstrip().startswith("```") for r in rows), len(rows)


for model, (old, new) in RUNS.items():
    a, b = cells(old), cells(new)
    print(f"\n{model}  ({OLD} -> {NEW}, dev, each prompt without its own examples)")
    print(f"{'prompt':16} {'msgs':>4} {'fields right':>14} {'msgs all right':>15} {'fixed':>6} {'broken':>7}")
    for p in PROMPT_NAMES:
        keys = sorted(k for k in a if k[0] == p)
        whole = [defaultdict(list), defaultdict(list)]
        for k in keys:
            whole[0][k[1]].append(a[k]); whole[1][k[1]].append(b[k])
        f0, f1 = sum(a[k] for k in keys), sum(b[k] for k in keys)
        m0, m1 = (sum(all(v) for v in w.values()) for w in whole)
        fixed = sum(not a[k] and b[k] for k in keys)
        broken = [f"{k[1]}.{k[2]}" for k in keys if a[k] and not b[k]]
        print(f"{p:16} {len(whole[0]):>4} {f'{f0} -> {f1}':>14} {f'{m0} -> {m1}':>15} {fixed:>6} {len(broken):>7}"
              + (f"   broken: {', '.join(broken)}" if broken else ""))
    (x0, n0), (x1, n1) = fenced(old), fenced(new)
    print(f"replies wrapped in ``` fences: {x0}/{n0} -> {x1}/{n1}")
