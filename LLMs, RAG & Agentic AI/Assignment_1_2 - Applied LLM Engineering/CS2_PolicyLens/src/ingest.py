"""PolicyLens ingestion: parse -> clean -> chunk -> enrich -> embed -> index, plus stage 7 (operate):
idempotent re-runs (unchanged files are skipped by sha256), delete-and-replace when a file changes,
superseded circulars flagged not-current, optional pruning of withdrawn ones, a log and an error report.

  python ingest.py --input data/pdfs --manifest data/manifest.csv --collection policylens_v1
  python ingest.py ... --collection policylens_v1_fixed      # same pipeline, fixed-size chunking
  python ingest.py ... --log logs/run2_rerun.log --prune
"""
import argparse, csv, json, logging, resource, sys, time, traceback
from datetime import datetime
from pathlib import Path
from settings import PIPELINE_VERSION, ROOT, load_config, strategy_for
from parse import parse_pdf
from clean import clean_document
from chunk import Tok, chunk_document
from enrich import embed_text, enrich, file_hash
from index import Index

log = logging.getLogger("policylens")


def setup_logging(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S")
    log.setLevel(logging.INFO)
    for h in (logging.FileHandler(path, mode="w"), logging.StreamHandler(sys.stdout)):
        h.setFormatter(fmt)
        log.addHandler(h)


def read_manifest(path):
    with open(path, newline="") as f:
        return {r["doc_id"]: r for r in csv.DictReader(f)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/pdfs")
    ap.add_argument("--manifest", default="data/manifest.csv")
    ap.add_argument("--collection", default="policylens_v1")
    ap.add_argument("--config")
    ap.add_argument("--log", help="log file (default logs/ingest_<collection>_<time>.log)")
    ap.add_argument("--prune", action="store_true", help="delete indexed documents that are no longer in the input")
    ap.add_argument("--rebuild", action="store_true", help="drop the collection first and ingest everything again")
    a = ap.parse_args()
    cfg = load_config(a.config)
    strategy = strategy_for(cfg, a.collection)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    setup_logging((ROOT / a.log).resolve() if a.log else cfg["paths"]["log_dir"] / f"ingest_{a.collection}_{stamp}.log")
    inp, manifest = (ROOT / a.input).resolve(), read_manifest((ROOT / a.manifest).resolve())
    idx = Index(cfg["paths"]["index_dir"], a.collection, cfg["index"], cfg["embed"]["dim"])
    tok, embedder = Tok(cfg["chunk"]["tokenizer"]), None
    if a.rebuild:
        idx.drop(cfg["index"], cfg["embed"]["dim"])
        log.info("rebuild: collection %s dropped and recreated", a.collection)
    before = idx.count()
    log.info("run start | collection=%s strategy=%s | %d files in %s | %d manifest rows | %d chunks already indexed",
             a.collection, strategy, len(list(inp.glob("*.pdf"))), inp, len(manifest), before)
    s = {"new": 0, "replaced": 0, "skipped_unchanged": 0, "failed": 0, "not_in_manifest": 0, "pages": 0, "ocr_pages": 0,
         "low_conf_ocr_pages": 0, "chunks_added": 0, "chunks_deleted": 0, "parse_s": 0.0, "embed_s": 0.0}
    errors, t0 = [], time.time()
    files = sorted(inp.glob("*.pdf"))
    for n, pdf in enumerate(files, 1):
        doc_id = pdf.stem
        doc = manifest.get(doc_id)
        if not doc:
            s["not_in_manifest"] += 1
            errors.append({"file": pdf.name, "error": "no manifest row"})
            log.warning("[%d/%d] %s: not in manifest, skipped", n, len(files), pdf.name)
            continue
        h = file_hash(pdf)
        old, old_ver = idx.doc_state(doc_id)
        if old == h and old_ver == PIPELINE_VERSION:
            s["skipped_unchanged"] += 1
            log.info("[%d/%d] %s: unchanged (sha256 %s..., pipeline %s), skipped", n, len(files), doc_id, h[:10], old_ver)
            continue
        try:
            t = time.time()
            pages = parse_pdf(pdf, cfg["parse"])
            crep = clean_document(pages, cfg["clean"])
            chunks = chunk_document(pages, strategy, cfg["chunk"])
            payloads = enrich(chunks, doc, h, strategy, pages)
            s["parse_s"] += time.time() - t
            ocr = [p for p in pages if p.method == "ocr"]
            low = [p.number for p in ocr if p.ocr_conf is not None and p.ocr_conf < cfg["parse"]["ocr_min_conf"]]
            bad_layer = sum(p.ocr_reason == "garbled text layer" for p in ocr)
            if embedder is None:
                from embed import Embedder
                embedder = Embedder(cfg["embed"])
            t = time.time()
            vecs = embedder.docs([embed_text(p) for p in payloads], count_tokens=tok.n)
            s["embed_s"] += time.time() - t
            if old:                                   # a revised file: drop every chunk of the old version first
                gone = idx.delete_doc(doc_id)
                s["chunks_deleted"] += gone
                s["replaced"] += 1
                why = (f"sha256 {old[:10]}... -> {h[:10]}..." if old != h else f"pipeline {old_ver} -> {PIPELINE_VERSION}")
                log.info("[%d/%d] %s: CHANGED (%s), deleted %d old chunks", n, len(files), doc_id, why, gone)
            else:
                s["new"] += 1
            idx.upsert(payloads, vecs)
            s["chunks_added"] += len(payloads)
            s["pages"] += len(pages); s["ocr_pages"] += len(ocr); s["low_conf_ocr_pages"] += len(low)
            s["garbled_layer_pages"] = s.get("garbled_layer_pages", 0) + bad_layer
            s["hindi_blocks_skipped"] = s.get("hindi_blocks_skipped", 0) + crep["hindi_blocks_skipped"]
            log.info("[%d/%d] %s: %d pages (%d OCR%s%s, %d two-column, %d tables) -> %d chunks | removed %d header/footer "
                     "lines (%.1f%% of chars)%s", n, len(files), doc_id, len(pages), len(ocr),
                     f" incl. {bad_layer} with a garbled text layer" if bad_layer else "",
                     f", low confidence on pages {low}" if low else "", sum(p.columns == 2 for p in pages),
                     sum(p.tables for p in pages), len(payloads), crep["removed_lines"], 100 * crep["removed_share"],
                     f" | {crep['hindi_blocks_skipped']} Hindi blocks kept out" if crep["hindi_blocks_skipped"] else "")
        except Exception as e:
            s["failed"] += 1
            errors.append({"file": pdf.name, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1500:]})
            log.error("[%d/%d] %s: FAILED %s: %s", n, len(files), doc_id, type(e).__name__, e)
    for doc_id, doc in manifest.items():              # newer circulars switch off the ones they supersede
        if doc.get("supersedes") and idx.mark_superseded(doc["supersedes"], doc_id):
            log.info("version: %s supersedes %s -> old chunks marked is_current=false", doc_id, doc["supersedes"])
    if a.prune:                                       # withdrawn circulars: in the index but no longer in the input
        for gone_id in sorted(idx.doc_ids() - {p.stem for p in files}):
            k = idx.delete_doc(gone_id)
            s["chunks_deleted"] += k
            log.info("prune: %s no longer in the input, deleted %d chunks", gone_id, k)
    keys = idx.all_keys()
    dups = len(keys) - len(set(keys))
    after = idx.count()
    took = time.time() - t0
    s.update({"collection": a.collection, "strategy": strategy, "files": len(files), "chunks_before": before,
              "chunks_after": after, "duplicate_chunks": dups, "seconds": round(took, 1),
              "embed_tokens": embedder.tokens if embedder else 0,
              "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1e6 if sys.platform == "darwin" else 1e3)),
              "seconds_per_100_pages": round(100 * (s["parse_s"] + s["embed_s"]) / s["pages"], 1) if s["pages"] else None})
    s["parse_s"], s["embed_s"] = round(s["parse_s"], 1), round(s["embed_s"], 1)
    log.info("run summary | %s", json.dumps(s))
    log.info("collection %s: %d -> %d chunks (%+d) | duplicates: %d | failed files: %d | %.0fs",
             a.collection, before, after, after - before, dups, s["failed"], took)
    out = cfg["paths"]["log_dir"]
    (out / f"summary_{a.collection}.json").write_text(json.dumps(s, indent=2) + "\n")
    if errors:
        (out / f"errors_{a.collection}_{stamp}.json").write_text(json.dumps(errors, indent=2) + "\n")
        log.info("error report: logs/errors_%s_%s.json", a.collection, stamp)


if __name__ == "__main__":
    main()
