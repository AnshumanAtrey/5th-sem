"""Index evidence: collection sizes, chunks per document, payload fields and sample records with metadata.
  python index_stats.py     ->  evidence/index_export.json and evidence/index_summary.md"""
import json, statistics
from collections import Counter
from settings import ROOT, load_config
from index import Index


def du(path):
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def main():
    cfg = load_config()
    out = {"index_dir_mb": round(du(cfg["paths"]["index_dir"]) / 1e6, 2), "collections": {}}
    md = [f"# index evidence\n\nQdrant local storage `index/`: {out['index_dir_mb']} MB on disk\n"]
    for strategy, name in cfg["index"]["collections"].items():
        idx = Index(cfg["paths"]["index_dir"], name, cfg["index"], cfg["embed"]["dim"])
        info = idx.client.get_collection(name)
        pts, offset, all_p = [], None, []
        while True:
            batch, offset = idx.client.scroll(name, limit=512, offset=offset, with_payload=True)
            all_p += [p.payload for p in batch]
            if offset is None:
                break
        per_doc = Counter(p["doc_id"] for p in all_p)
        toks = [p["n_tokens"] for p in all_p]
        samples = [all_p[i] for i in range(0, len(all_p), max(1, len(all_p) // 4))][:4] if all_p else []
        for s in samples:
            s["text"] = s["text"][:240] + "..."
        out["collections"][name] = {
            "strategy": strategy, "points": len(all_p), "vector_size": info.config.params.vectors.size,
            "distance": str(info.config.params.vectors.distance), "documents": len(per_doc),
            "chunk_tokens": {"min": min(toks), "median": statistics.median(toks), "max": max(toks),
                             "under_300": sum(t < 300 for t in toks), "over_800": sum(t > 800 for t in toks)} if toks else {},
            "short_chunks_from_short_docs": sum(1 for p in all_p if p["n_tokens"] < 300 and per_doc[p["doc_id"]] == 1),
            "chunks_with_tables": sum(p["has_table"] for p in all_p), "chunks_from_ocr_pages": sum(p["ocr"] for p in all_p),
            "not_current": sum(not p["is_current"] for p in all_p), "payload_fields": sorted(all_p[0]) if all_p else [],
            "chunks_per_document": dict(sorted(per_doc.items())), "sample_records": samples}
        c = out["collections"][name]
        md += [f"## `{name}` ({strategy} chunking)\n", f"- points: **{c['points']}** from {c['documents']} documents, "
               f"vectors {c['vector_size']}-d, {c['distance']}",
               f"- chunk size (cl100k tokens): {c['chunk_tokens']}",
               f"- chunks holding a table: {c['chunks_with_tables']} · from OCR pages: {c['chunks_from_ocr_pages']} · "
               f"flagged superseded: {c['not_current']}",
               f"- payload fields: {', '.join(c['payload_fields'])}\n"]
        if samples:
            md += ["sample record:\n", "```json", json.dumps(samples[1 if len(samples) > 1 else 0], indent=2,
                                                            ensure_ascii=False)[:1800], "```\n"]
    (ROOT / "evidence").mkdir(exist_ok=True)
    (ROOT / "evidence" / "index_export.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    (ROOT / "evidence" / "index_summary.md").write_text("\n".join(md) + "\n")
    print("\n".join(md)[:3000])


if __name__ == "__main__":
    main()
