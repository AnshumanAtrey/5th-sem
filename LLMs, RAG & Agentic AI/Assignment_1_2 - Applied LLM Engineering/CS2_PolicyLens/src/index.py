"""Stage 6 - index. Qdrant collection (cosine) with the chunk metadata as payload.
Local mode (embedded, on disk) does exact search; pointing QdrantClient at a server switches to HNSW
with the m / ef_construct from config.yaml - no other change."""
import uuid
from qdrant_client import QdrantClient, models

NS = uuid.UUID("7d3c2f4e-1a2b-4c5d-9e8f-0a1b2c3d4e5f")
_CLIENTS = {}     # Qdrant local mode allows one client per storage folder: share it between collections


def point_id(collection, p):
    """Deterministic id: the same chunk of the same file version always lands on the same point (no duplicates)."""
    return str(uuid.uuid5(NS, f"{collection}/{p['doc_id']}/{p['chunk_strategy']}/{p['chunk_index']}/{p['source_hash']}"))


def _filter(**eq):
    return models.Filter(must=[models.FieldCondition(key=k, match=models.MatchValue(value=v)) for k, v in eq.items()])


class Index:
    def __init__(self, path, collection, cfg, dim):
        path.mkdir(parents=True, exist_ok=True)
        if str(path) not in _CLIENTS:
            _CLIENTS[str(path)] = QdrantClient(path=str(path))
        self.client, self.name = _CLIENTS[str(path)], collection
        if not self.client.collection_exists(collection):
            self.client.create_collection(
                collection, vectors_config=models.VectorParams(size=dim, distance=models.Distance[cfg["distance"].upper()]),
                hnsw_config=models.HnswConfigDiff(**cfg["hnsw"]))

    def count(self, **eq):
        return self.client.count(self.name, count_filter=_filter(**eq) if eq else None, exact=True).count

    def doc_state(self, doc_id):
        """(source_hash, pipeline_version) of what is indexed for this document, or (None, None)."""
        pts, _ = self.client.scroll(self.name, scroll_filter=_filter(doc_id=doc_id), limit=1,
                                    with_payload=["source_hash", "pipeline_version"])
        return (pts[0].payload["source_hash"], pts[0].payload.get("pipeline_version")) if pts else (None, None)

    def drop(self, cfg, dim):
        self.client.delete_collection(self.name)
        self.client.create_collection(
            self.name, vectors_config=models.VectorParams(size=dim, distance=models.Distance[cfg["distance"].upper()]),
            hnsw_config=models.HnswConfigDiff(**cfg["hnsw"]))

    def doc_ids(self):
        seen, offset = set(), None
        while True:
            pts, offset = self.client.scroll(self.name, limit=512, offset=offset, with_payload=["doc_id"])
            seen |= {p.payload["doc_id"] for p in pts}
            if offset is None:
                return seen

    def delete_doc(self, doc_id):
        n = self.count(doc_id=doc_id)
        if n:
            self.client.delete(self.name, points_selector=models.FilterSelector(filter=_filter(doc_id=doc_id)))
        return n

    def upsert(self, payloads, vectors, batch=128):
        for i in range(0, len(payloads), batch):
            self.client.upsert(self.name, points=[
                models.PointStruct(id=point_id(self.name, p), vector=v.tolist(), payload=p)
                for p, v in zip(payloads[i:i + batch], vectors[i:i + batch])])

    def mark_superseded(self, old_doc_id, new_doc_id):
        if self.count(doc_id=old_doc_id):
            self.client.set_payload(self.name, payload={"is_current": False, "superseded_by": new_doc_id},
                                    points=models.FilterSelector(filter=_filter(doc_id=old_doc_id)))
            return True
        return False

    def search(self, vector, k, must=None, current_only=True):
        conds = [models.FieldCondition(key=key, match=models.MatchValue(value=val)) for key, val in (must or {}).items()]
        if current_only:
            conds.append(models.FieldCondition(key="is_current", match=models.MatchValue(value=True)))
        res = self.client.query_points(self.name, query=vector.tolist(), limit=k,
                                       query_filter=models.Filter(must=conds) if conds else None, with_payload=True)
        return res.points

    def all_keys(self):
        """(doc_id, chunk_index) for every point: used to prove a re-run created no duplicates."""
        keys, offset = [], None
        while True:
            pts, offset = self.client.scroll(self.name, limit=512, offset=offset, with_payload=["doc_id", "chunk_index"])
            keys += [(p.payload["doc_id"], p.payload["chunk_index"]) for p in pts]
            if offset is None:
                return keys
