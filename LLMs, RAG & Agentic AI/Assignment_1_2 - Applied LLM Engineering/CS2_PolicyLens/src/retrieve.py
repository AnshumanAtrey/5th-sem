"""Retrieval on top of the index: dense (vectors only), hybrid (dense + BM25 fused with reciprocal rank fusion),
and an optional cross-encoder re-rank of the top candidates. Same filters (metadata + is_current) everywhere.

dense   = what the chunking comparison uses (parser + embedder + index held constant)
hybrid  = exact terms and numbers ("NBFC-MFI", "rule 9A", "25 per cent") are where pure vectors are weakest
rerank  = a cross-encoder reads question + chunk together, fixes "right document, wrong passage"
"""
import re
from collections import namedtuple
from embed import Embedder
from index import Index

Hit = namedtuple("Hit", "payload score")
TOKEN = re.compile(r"[a-z0-9]+(?:[.-][a-z0-9]+)*")


def tokens(text):
    return TOKEN.findall(text.lower().replace(",", ""))     # "₹20,000" -> "20000", "rule 9a", "nbfc-mfi"


class Retriever:
    def __init__(self, cfg, collection, mode="dense", rerank=False, embedder=None):
        self.cfg, self.mode, self.r = cfg, mode, cfg["retrieval"]
        self.idx = Index(cfg["paths"]["index_dir"], collection, cfg["index"], cfg["embed"]["dim"])
        self.emb = embedder or Embedder(cfg["embed"])
        self.bm25 = self.payloads = None
        self.reranker = None
        if rerank:
            from fastembed.rerank.cross_encoder import TextCrossEncoder
            self.reranker = TextCrossEncoder(self.r["rerank_model"], cache_dir=cfg["embed"]["cache_dir"])

    def _bm25(self):
        if self.bm25 is None:                      # built once from the collection's own chunk texts
            from rank_bm25 import BM25Okapi
            self.payloads, offset = [], None
            while True:
                pts, offset = self.idx.client.scroll(self.idx.name, limit=512, offset=offset, with_payload=True)
                self.payloads += [p.payload for p in pts]
                if offset is None:
                    break
            self.bm25 = BM25Okapi([tokens(p["title"] + " " + p["section_title"] + " " + p["text"]) for p in self.payloads])
        return self.bm25

    def search(self, query, k, must=None, current_only=True):
        n = max(k, self.r["candidates"])
        dense = [Hit(h.payload, h.score) for h in self.idx.search(self.emb.query(query), n, must, current_only)]
        if self.mode == "hybrid":
            bm = self._bm25()
            scores = bm.get_scores(tokens(query))
            ok = lambda p: (not current_only or p["is_current"]) and all(p.get(a) == b for a, b in (must or {}).items())
            order = sorted((i for i in range(len(scores)) if ok(self.payloads[i])), key=lambda i: -scores[i])[:n]
            fused = {}
            key = lambda p: (p["doc_id"], p["chunk_index"])
            for rank, h in enumerate(dense, 1):
                fused.setdefault(key(h.payload), [h.payload, 0.0])[1] += 1 / (self.r["rrf_k"] + rank)
            for rank, i in enumerate(order, 1):
                fused.setdefault(key(self.payloads[i]), [self.payloads[i], 0.0])[1] += 1 / (self.r["rrf_k"] + rank)
            hits = [Hit(p, s) for p, s in sorted(fused.values(), key=lambda x: -x[1])]
        else:
            hits = dense
        if self.reranker:
            top = hits[:self.r["rerank_top"]]
            docs = [h.payload["title"] + " | " + h.payload["section_title"] + "\n" + h.payload["text"] for h in top]
            scores = list(self.reranker.rerank(query, docs, batch_size=1))
            hits = [Hit(h.payload, float(s)) for h, s in sorted(zip(top, scores), key=lambda x: -x[1])] + hits[len(top):]
        return hits[:k]
