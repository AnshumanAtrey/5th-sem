"""Semantic search over the index.

  python search.py "cash disbursement limit for secured loans" --top_k 5 --filter issuer=RBI
  python search.py "..." --collection policylens_v1_fixed --show-page

prints: rank, score, document title, page range, section, first 200 characters of the chunk.
--show-page renders the top hit's cited page (with the passage highlighted) to demo/cited_<doc>_p<page>.png"""
import argparse, re, time
from settings import ROOT, load_config
from retrieve import Retriever


def parse_filters(items):
    out = {}
    for it in items or []:
        k, _, v = it.partition("=")
        if not v:
            raise SystemExit(f"bad --filter {it!r}, use key=value (e.g. issuer=RBI)")
        out[k.strip()] = {"true": True, "false": False}.get(v.strip().lower(), v.strip())
    return out


def show_page(hit, cfg):
    import pymupdf
    p = hit.payload
    doc = pymupdf.open(cfg["paths"]["pdf_dir"] / f"{p['doc_id']}.pdf")
    page = doc[p["page_start"] - 1]
    words = re.findall(r"\S+", p["text"])
    for size in (12, 8, 5):                  # highlight the first phrase of the passage that matches the page text
        quads = page.search_for(" ".join(words[:size]), quads=True) if len(words) >= size else []
        if quads:
            page.add_highlight_annot(quads)
            break
    out = ROOT / "demo" / f"cited_{p['doc_id']}_p{p['page_start']}.png"
    out.parent.mkdir(exist_ok=True)
    page.get_pixmap(dpi=110).save(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--top_k", type=int, default=5)
    ap.add_argument("--filter", action="append", help="metadata filter key=value, repeatable (issuer=RBI, has_table=true)")
    ap.add_argument("--collection", default="policylens_v1")
    ap.add_argument("--include-superseded", action="store_true")
    ap.add_argument("--show-page", action="store_true")
    ap.add_argument("--mode", choices=["dense", "hybrid"], default="dense")
    ap.add_argument("--rerank", action="store_true")
    ap.add_argument("--config")
    a = ap.parse_args()
    cfg = load_config(a.config)
    ret = Retriever(cfg, a.collection, a.mode, a.rerank)
    t = time.perf_counter()
    hits = ret.search(a.query, a.top_k, parse_filters(a.filter), current_only=not a.include_superseded)
    ms = 1000 * (time.perf_counter() - t)
    print(f'query: "{a.query}" | collection {a.collection} | {a.mode}{" + rerank" if a.rerank else ""} | '
          f'filter {a.filter or "-"} | {len(hits)} hits in {ms:.0f} ms\n')
    for r, h in enumerate(hits, 1):
        p = h.payload
        pages = f"p.{p['page_start']}" + (f"-{p['page_end']}" if p["page_end"] != p["page_start"] else "")
        snippet = re.sub(r"\s+", " ", p["text"])[:200]
        print(f"{r}. score {h.score:.3f} | {p['title']} ({p['issuer']}, {p['issue_date']}) | {pages} | "
              f"section: {p['section_title'] or '-'}\n   {snippet}\n")
    if a.show_page and hits:
        print("cited page ->", show_page(hits[0], cfg))


if __name__ == "__main__":
    main()
