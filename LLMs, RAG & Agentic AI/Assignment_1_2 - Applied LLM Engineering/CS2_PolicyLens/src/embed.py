"""Stage 5 - embed. Chunks -> L2-normalised vectors in batches, with retries and back-off.
Runs nomic-embed-text-v1.5 (quantised ONNX) locally through fastembed, so there is no API bill or rate limit;
the retry/back-off wrapper is the same one a hosted embedding API would need."""
import logging, time
import numpy as np

log = logging.getLogger("policylens")


class Embedder:
    def __init__(self, cfg):
        from fastembed import TextEmbedding            # imported lazily: an unchanged re-run never loads the model
        self.cfg = cfg
        self.model = TextEmbedding(cfg["model"], cache_dir=cfg["cache_dir"])
        self.tokens = 0

    def _batch(self, texts):
        for attempt in range(self.cfg["max_retries"]):
            try:
                vecs = np.array(list(self.model.embed(texts, batch_size=self.cfg["onnx_batch"])), dtype=np.float32)
                if vecs.shape != (len(texts), self.cfg["dim"]):
                    raise ValueError(f"got vectors of shape {vecs.shape}")
                return vecs / np.linalg.norm(vecs, axis=1, keepdims=True)
            except Exception as e:                      # a hosted API would raise 429 / 5xx here
                wait = 2 ** attempt
                log.warning("embed batch failed (%s), retry %d in %ds", e, attempt + 1, wait)
                time.sleep(wait)
        raise RuntimeError("embedding failed after retries")

    def docs(self, texts, count_tokens=None):
        out, bs = [], self.cfg["batch_size"]
        for i in range(0, len(texts), bs):
            batch = [self.cfg["doc_prefix"] + t for t in texts[i:i + bs]]
            if count_tokens:
                self.tokens += sum(count_tokens(t) for t in batch)
            out.append(self._batch(batch))
        return np.vstack(out) if out else np.zeros((0, self.cfg["dim"]), dtype=np.float32)

    def query(self, text):
        return self._batch([self.cfg["query_prefix"] + text])[0]
