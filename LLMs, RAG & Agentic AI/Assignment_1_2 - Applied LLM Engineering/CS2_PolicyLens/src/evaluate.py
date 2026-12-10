"""Retrieval evaluation on the 25 gold questions, for every chunking strategy (same parser + embedder).
A hit = a retrieved chunk from the gold document whose page range overlaps a gold page.

  python evaluate.py --all     ->  eval/metrics.csv, eval/retrieval_log.csv, eval/disagreements.md
                                  (25 original + 10 held-out questions x dense / dense+rerank / hybrid / hybrid+rerank)
  python evaluate.py --questions eval/questions.csv --mode hybrid      (one set, one setup -> *_custom files)
"""
import argparse, csv, statistics, time
from settings import ROOT, load_config
from embed import Embedder
from retrieve import Retriever

KS = (3, 5, 10)


def first_hit(hits, gold_doc, gold_pages):
    for r, h in enumerate(hits, 1):
        p = h.payload
        if p["doc_id"] == gold_doc and any(p["page_start"] <= g <= p["page_end"] for g in gold_pages):
            return r
    return None


def summarise(rows):
    n = len(rows)
    out = {f"recall@{k}": sum(r["rank"] is not None and r["rank"] <= k for r in rows) / n for k in KS}
    out["mrr@10"] = sum(1 / r["rank"] for r in rows if r["rank"]) / n
    return out


SETS = [("original", "eval/questions.csv"), ("heldout", "eval/questions_heldout.csv")]
MODES = [("dense", False), ("dense", True), ("hybrid", False), ("hybrid", True)]


def evaluate(cfg, emb, qs, manifest, cols, mode, rerank, qset):
    """One question set x one retrieval mode over every collection -> (log rows, metric rows, ranks)."""
    label = mode + ("+rerank" if rerank else "")
    log_rows, metric_rows, ranks = [], [], {}
    for col in cols:
        ret = Retriever(cfg, col, mode, rerank, embedder=emb)
        rows, lat = [], []
        for q in qs:
            gold_pages = [int(x) for x in str(q["gold_pages"]).replace(",", ";").split(";") if x.strip()]
            t = time.perf_counter()
            hits = ret.search(q["question"], max(KS))      # same default as search.py: current versions only
            lat.append(1000 * (time.perf_counter() - t))
            rank = first_hit(hits, q["gold_doc_id"], gold_pages)
            doc = manifest.get(q["gold_doc_id"], {})
            rows.append({"rank": rank, "type": q["question_type"], "text_type": doc.get("text_type", ""),
                         "layout": doc.get("layout", "")})
            ranks[(col, q["qid"])] = rank
            top = [f"{h.payload['doc_id']}:p{h.payload['page_start']}-{h.payload['page_end']}" for h in hits[:5]]
            log_rows.append({"question_set": qset, "mode": label, "collection": col, "qid": q["qid"],
                             "question_type": q["question_type"], "question": q["question"],
                             "gold_doc_id": q["gold_doc_id"], "gold_pages": q["gold_pages"], "first_hit_rank": rank or "",
                             **{f"hit@{k}": int(bool(rank and rank <= k)) for k in KS},
                             "top1_score": round(hits[0].score, 4) if hits else "", "top5": " ; ".join(top),
                             "query_ms": round(lat[-1], 1)})
        groups = {"all": rows}
        for key in ("type", "text_type", "layout"):
            for val in sorted({r[key] for r in rows if r[key]}):
                groups[f"{key}={val}"] = [r for r in rows if r[key] == val]
        for g, rs in groups.items():
            metric_rows.append({"question_set": qset, "mode": label, "collection": col, "subset": g, "n": len(rs),
                                **{k: round(v, 3) for k, v in summarise(rs).items()},
                                "mean_query_ms": round(statistics.mean(lat), 1) if g == "all" else ""})
        print(f"{qset:9} {label:14} {col:20} " + "  ".join(f"{k} {v:.3f}" for k, v in summarise(rows).items()) +
              f"  | {statistics.mean(lat):.0f} ms/query")
    return log_rows, metric_rows, ranks


def disagreements(qs, ranks, a_, b_, title):
    lines = [f"## {title}", "", f"| qid | type | question | rank {a_} | rank {b_} |", "|---|---|---|---|---|"]
    diff = [q for q in qs if ranks[(a_, q["qid"])] != ranks[(b_, q["qid"])]]
    key = lambda q: -abs((ranks[(a_, q["qid"])] or 11) - (ranks[(b_, q["qid"])] or 11))
    for q in sorted(diff, key=key):
        lines.append(f"| {q['qid']} | {q['question_type']} | {q['question']} | {ranks[(a_, q['qid'])] or 'miss'} | "
                     f"{ranks[(b_, q['qid'])] or 'miss'} |")
    return lines + [""]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="both question sets x all four retrieval setups (the report's numbers)")
    ap.add_argument("--questions", default="eval/questions.csv")
    ap.add_argument("--collections", nargs="*")
    ap.add_argument("--config")
    ap.add_argument("--mode", choices=["dense", "hybrid"], default="dense")
    ap.add_argument("--rerank", action="store_true", help="cross-encoder re-rank of the top candidates")
    a = ap.parse_args()
    cfg = load_config(a.config)
    cols = a.collections or list(cfg["index"]["collections"].values())
    manifest = {r["doc_id"]: r for r in csv.DictReader(open(cfg["paths"]["manifest"]))}
    emb = Embedder(cfg["embed"])
    runs = [(n, f, m, r) for n, f in SETS for m, r in MODES] if a.all else [("custom", a.questions, a.mode, a.rerank)]
    logs, metrics, md = [], [], ["# where the chunking strategies disagree (dense retrieval)", ""]
    for qset, qfile, mode, rerank in runs:
        qs = list(csv.DictReader(open(ROOT / qfile)))
        lr, mr, ranks = evaluate(cfg, emb, qs, manifest, cols, mode, rerank, qset)
        logs += lr; metrics += mr
        if mode == "dense" and not rerank and len(cols) >= 2:
            md += disagreements(qs, ranks, cols[0], cols[1], f"{qset} questions")
    sfx = "" if a.all else "_custom"
    write(ROOT / "eval" / f"metrics{sfx}.csv", metrics)
    write(ROOT / "eval" / f"retrieval_log{sfx}.csv", logs)
    if len(md) > 2:
        (ROOT / "eval" / f"disagreements{sfx}.md").write_text("\n".join(md) + "\n")
    print(f"-> eval/metrics{sfx}.csv, eval/retrieval_log{sfx}.csv, eval/disagreements{sfx}.md")


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
