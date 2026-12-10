"""Stage 4 - enrich. Metadata on every chunk: what it is (citation), what it can be filtered on, and which
version of the source it came from (version control)."""
import hashlib
from datetime import datetime, timezone
from settings import PIPELINE_VERSION


def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def enrich(chunks, doc, source_hash, strategy, pages):
    """doc = the manifest row. Returns one payload dict per chunk."""
    ocr_pages = {p.number for p in pages if p.method == "ocr"}
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    out = []
    for c in chunks:
        span = range(c.page_start, c.page_end + 1)
        out.append({
            # citation
            "doc_id": doc["doc_id"], "title": doc["title"], "url": doc.get("url", ""),
            "page_start": c.page_start, "page_end": c.page_end, "section_title": c.section_title,
            # filtering
            "issuer": doc.get("issuer", ""), "issue_date": doc.get("issue_date", ""),
            "text_type": doc.get("text_type", ""), "has_table": c.has_table,
            "ocr": any(p in ocr_pages for p in span),
            # version control
            "source_hash": source_hash, "supersedes": doc.get("supersedes", "") or "", "is_current": True,
            "superseded_by": "", "ingested_at": now, "pipeline_version": PIPELINE_VERSION,
            # the chunk itself
            "chunk_strategy": strategy, "chunk_index": c.index, "n_tokens": c.n_tokens, "text": c.text,
        })
    return out


def embed_text(payload):
    """What gets embedded: a short context header (document + section) then the chunk. Same for both strategies."""
    head = payload["title"] + (f" | {payload['section_title']}" if payload["section_title"] else "")
    return f"{head}\n{payload['text']}"
