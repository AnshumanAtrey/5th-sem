"""Score every logged run against the gold labels.

  python metrics.py --split test

writes
  outputs/results.csv               one row per prompt, mean and sd over the runs
  outputs/metrics/per_field.csv     exact match, precision, recall, F1, hallucination per field
  outputs/metrics/confusion_*.csv   claim_type and urgency confusion matrices (run 1)
  outputs/metrics/slices.csv        accuracy on the hard slices (ambiguous, multi-incident, Hinglish ...)
  outputs/metrics/per_message.csv   every message x field x run, used by errors.py
"""
import argparse, csv, json, statistics as st
from collections import defaultdict
from common import CLAIM_TYPES, URGENCY, FIELDS, KEYS, OUTPUTS, field_correct, load
from parse import parse
from prompts import PROMPT_NAMES, COT_PROMPTS, LABEL
import llm

SLICES = ["ambiguous_theft_glass", "multi_incident", "hinglish", "forwarded_chain", "non_claim", "typo", "relative_date"]
INVALID = "INVALID"


# ---------- metric primitives (unit-tested in test_metrics.py) ----------
def accuracy(gold, pred):
    return sum(g == p for g, p in zip(gold, pred)) / len(gold)


def macro_f1(gold, pred, labels):
    """Mean F1 over the classes present in gold; a prediction outside `labels` only ever counts as wrong."""
    f1s = []
    for c in labels:
        tp = sum(g == c and p == c for g, p in zip(gold, pred))
        fp = sum(g != c and p == c for g, p in zip(gold, pred))
        fn = sum(g == c and p != c for g, p in zip(gold, pred))
        if tp + fn == 0:
            continue
        f1s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return sum(f1s) / len(f1s)


def confusion(gold, pred, labels):
    cols = labels + [INVALID]
    m = {g: {c: 0 for c in cols} for g in labels}
    for g, p in zip(gold, pred):
        m[g][p if p in labels else INVALID] += 1
    return m


def slot_prf(items):
    """items: (pred_value_or_None, gold_value_or_None, correct). A wrong non-null value is a FP and a FN."""
    tp = sum(1 for p, g, ok in items if p is not None and ok)
    fp = sum(1 for p, g, ok in items if p is not None and not ok)
    fn = sum(1 for p, g, ok in items if g is not None and not (p is not None and ok))
    prec = tp / (tp + fp) if tp + fp else 1.0
    rec = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return prec, rec, f1


# ---------- scoring ----------
def read_run(prompt, split, run):
    path = OUTPUTS / "raw" / prompt / f"{split}_run{run}.jsonl"
    if not path.exists():
        return {}
    return {r["id"]: r for r in map(json.loads, path.read_text().splitlines())}


def score_run(recs, rows, cot):
    """Metrics for one prompt x one run, plus the per-message detail."""
    detail, ct_g, ct_p, ur_g, ur_p = [], [], [], [], []
    slots = defaultdict(list)
    hall = defaultdict(lambda: [0, 0])          # field -> [values invented where gold is null, gold-null count]
    jsn = sch = fmt = full = 0
    tin, tout, lat = [], [], []
    for rec in recs:
        g, row = rec["gold"], rows[rec["id"]]
        res = parse(row["response"], cot)
        pred = res["pred"]
        jsn += res["json_ok"]; sch += res["schema_ok"]; fmt += res["format_ok"]
        u = row.get("usage") or {}
        tin.append(u.get("prompt_tokens", 0)); tout.append(u.get("completion_tokens", 0)); lat.append(row["latency_s"])
        pc = pred["claim_type"] if pred and pred["claim_type"] in CLAIM_TYPES else INVALID
        pu = pred["urgency"] if pred and pred["urgency"] in URGENCY else INVALID
        ct_g.append(g["claim_type"]); ct_p.append(pc); ur_g.append(g["urgency"]); ur_p.append(pu)
        ok_all = pc == g["claim_type"] and pu == g["urgency"]
        per = {"claim_type": (pc, g["claim_type"], pc == g["claim_type"]),
               "urgency": (pu, g["urgency"], pu == g["urgency"])}
        for f in FIELDS:
            pv = pred[f] if pred else None
            ok = bool(pred) and field_correct(f, pv, g[f])
            per[f] = (pv if pred else INVALID, g[f], ok)
            slots[f].append((pv, g[f], ok))
            if pred and g[f] is None:
                hall[f][1] += 1
                hall[f][0] += pv is not None
            ok_all &= ok
        full += ok_all
        detail.append({"id": rec["id"], "tags": rec["tags"], "parsed": res, "per": per, "all_ok": ok_all})
    n = len(recs)
    m = {"claim_type_acc": accuracy(ct_g, ct_p), "claim_type_macro_f1": macro_f1(ct_g, ct_p, CLAIM_TYPES),
         "urgency_acc": accuracy(ur_g, ur_p), "urgency_macro_f1": macro_f1(ur_g, ur_p, URGENCY),
         "json_valid": jsn / n, "schema_valid": sch / n, "format_ok": fmt / n, "fully_correct": full / n,
         "mean_prompt_tokens": st.mean(tin), "mean_completion_tokens": st.mean(tout),
         "mean_latency_s": st.mean(lat), "p95_latency_s": sorted(lat)[int(0.95 * (n - 1))]}
    m["cost_per_1000_usd"] = 1000 * llm.cost_usd(m["mean_prompt_tokens"], m["mean_completion_tokens"])
    all_slots = [x for f in FIELDS for x in slots[f]]
    m["extraction_micro_f1"] = slot_prf(all_slots)[2]
    m["field_exact_match"] = sum(ok for _, _, ok in all_slots) / len(all_slots)
    inv, base = sum(h[0] for h in hall.values()), sum(h[1] for h in hall.values())
    m["hallucination_rate"] = inv / base if base else 0.0
    inj = [d for d, r in zip(detail, recs) if r["gold"]["injury_reported"] is True]
    high = [d for d, r in zip(detail, recs) if r["gold"]["urgency"] == "high"]
    m["injury_to_high_recall"] = sum(d["per"]["urgency"][0] == "high" for d in inj) / len(inj) if inj else None
    m["injury_flag_recall"] = sum(d["per"]["injury_reported"][0] is True for d in inj) / len(inj) if inj else None
    m["high_urgency_recall"] = sum(d["per"]["urgency"][0] == "high" for d in high) / len(high) if high else None
    per_field = {}
    for f in FIELDS:
        p, r, f1 = slot_prf(slots[f])
        per_field[f] = {"exact_match": sum(ok for *_, ok in slots[f]) / n, "precision": p, "recall": r, "f1": f1,
                        "hallucination": hall[f][0] / hall[f][1] if hall[f][1] else 0.0}
    slices = {}
    for tag in SLICES:
        ds = [d for d in detail if tag in d["tags"]]
        if ds:
            slices[tag] = {"n": len(ds), "claim_type_acc": sum(d["per"]["claim_type"][2] for d in ds) / len(ds),
                           "urgency_acc": sum(d["per"]["urgency"][2] for d in ds) / len(ds),
                           "fully_correct": sum(d["all_ok"] for d in ds) / len(ds)}
    return {"m": m, "per_field": per_field, "slices": slices, "detail": detail,
            "confusion": {"claim_type": confusion(ct_g, ct_p, CLAIM_TYPES), "urgency": confusion(ur_g, ur_p, URGENCY)}}


def agreement(runs_detail):
    """Share of messages whose normalised output is identical in every run (full JSON, and claim_type only)."""
    n = len(runs_detail[0])
    same_full = same_ct = 0
    for i in range(n):
        outs = [json.dumps(r[i]["parsed"]["pred"], sort_keys=True) for r in runs_detail]
        cts = [r[i]["per"]["claim_type"][0] for r in runs_detail]
        same_full += len(set(outs)) == 1
        same_ct += len(set(cts)) == 1
    return same_full / n, same_ct / n


def mean_sd(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return None, None
    return st.mean(vals), (st.stdev(vals) if len(vals) > 1 else 0.0)


def main(split):
    recs = load(split)
    ids = {r["id"] for r in recs}
    (OUTPUTS / "metrics").mkdir(parents=True, exist_ok=True)
    results, pf_rows, sl_rows, pm_rows = [], [], [], []
    for p in PROMPT_NAMES:
        runs = []
        for k in range(1, 10):
            rows = read_run(p, split, k)
            if not rows:
                break
            if set(rows) != ids:
                print(f"  ! {p} run {k}: {len(rows)}/{len(ids)} messages logged, skipping this run until complete")
                continue
            runs.append((k, score_run(recs, rows, p in COT_PROMPTS)))
        if not runs:
            continue
        row = {"prompt": p, "label": LABEL[p], "runs": len(runs), "n_messages": len(recs)}
        for key in runs[0][1]["m"]:
            mu, sd = mean_sd([s["m"][key] for _, s in runs])
            row[key], row[key + "_sd"] = mu, sd
        if len(runs) > 1:
            row["run_agreement_full_json"], row["run_agreement_claim_type"] = agreement([s["detail"] for _, s in runs])
        results.append(row)
        for f in FIELDS:
            out = {"prompt": p, "field": f}
            for key in ("exact_match", "precision", "recall", "f1", "hallucination"):
                out[key] = mean_sd([s["per_field"][f][key] for _, s in runs])[0]
            pf_rows.append(out)
        for tag in runs[0][1]["slices"]:
            out = {"prompt": p, "slice": tag, "n": runs[0][1]["slices"][tag]["n"]}
            for key in ("claim_type_acc", "urgency_acc", "fully_correct"):
                out[key] = mean_sd([s["slices"][tag][key] for _, s in runs])[0]
            sl_rows.append(out)
        first = runs[0][1]
        for task, mat in first["confusion"].items():
            with (OUTPUTS / "metrics" / f"confusion_{p}_{task}.csv").open("w", newline="") as fh:
                w = csv.writer(fh)
                cols = list(next(iter(mat.values())))
                w.writerow(["gold \\ predicted"] + cols)
                for g, cnt in mat.items():
                    w.writerow([g] + [cnt[c] for c in cols])
        for k, s in runs:
            for d in s["detail"]:
                for key, (pv, gv, ok) in d["per"].items():
                    pm_rows.append({"prompt": p, "run": k, "id": d["id"], "field": key,
                                    "gold": json.dumps(gv, ensure_ascii=False), "pred": json.dumps(pv, ensure_ascii=False),
                                    "correct": int(ok), "json_ok": int(d["parsed"]["json_ok"]),
                                    "schema_ok": int(d["parsed"]["schema_ok"]), "tags": " ".join(d["tags"])})
    if not results:
        raise SystemExit(f"no complete runs for split {split!r} yet")
    write_csv(OUTPUTS / ("results.csv" if split == "test" else f"results_{split}.csv"), results)
    sfx = "" if split == "test" else f"_{split}"
    write_csv(OUTPUTS / "metrics" / f"per_field{sfx}.csv", pf_rows)
    write_csv(OUTPUTS / "metrics" / f"slices{sfx}.csv", sl_rows)
    write_csv(OUTPUTS / "metrics" / f"per_message{sfx}.csv", pm_rows)
    show(results)


def write_csv(path, rows):
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})


def show(results):
    cols = [("claim_type_acc", "type acc"), ("claim_type_macro_f1", "type F1"), ("urgency_acc", "urg acc"),
            ("extraction_micro_f1", "extr F1"), ("hallucination_rate", "halluc"), ("schema_valid", "schema"),
            ("injury_to_high_recall", "inj->high"), ("mean_prompt_tokens", "tok in"), ("mean_completion_tokens", "tok out"),
            ("mean_latency_s", "lat s"), ("cost_per_1000_usd", "$/1k")]
    print(f"{'prompt':20}{'runs':>5}" + "".join(f"{h:>10}" for _, h in cols))
    for r in results:
        cells = []
        for k, _ in cols:
            v = r.get(k)
            cells.append(f"{'-':>10}" if v is None else f"{v:10.0f}" if k.startswith("mean_") and "tokens" in k
                         else f"{v:10.2f}" if k == "mean_latency_s" else f"{v:10.3f}")
        print(f"{r['label']:20}{r['runs']:>5}" + "".join(cells))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], default="test")
    main(ap.parse_args().split)
