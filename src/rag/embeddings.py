"""Embedding backends with one small interface."""
import hashlib
import math
import re
from functools import lru_cache

from config.settings import get_settings


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer  # slow import, so done lazily

        self.name = f"st:{model_name}"
        self.model = SentenceTransformer(model_name)
        # BGE models expect this instruction on queries (not on documents).
        self.query_prefix = ("Represent this sentence for searching relevant passages: "
                             if "bge-" in model_name.lower() else "")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.model.encode(texts, normalize_embeddings=True, batch_size=64).tolist()

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([self.query_prefix + text])[0]


class HashingEmbedder:
    """Hashed bag of words. It matches shared words only and does NOT understand meaning."""
    name = "hashing"
    DIM = 1024
    STOP = frozenset("a an and are as at be by for from i in is it me my of on or so that the this to with "
                     "want need looking some something good".split())

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.DIM
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            if word in self.STOP:
                continue
            word = re.sub(r"(ing|ers|er|es|s)$", "", word) if len(word) > 4 else word
            index = int.from_bytes(hashlib.md5(word.encode()).digest()[:4], "big") % self.DIM
            vector[index] += 1.0
        norm = math.sqrt(sum(v * v for v in vector)) or 1.0
        if not any(vector):
            vector[0] = 1.0
        return [v / norm for v in vector]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


@lru_cache
def get_embedder():
    settings = get_settings()
    if settings.embedding_backend == "hashing":
        return HashingEmbedder()
    if settings.embedding_backend == "sentence-transformers":
        return SentenceTransformerEmbedder(settings.embedding_model)
    raise ValueError(f"Unknown EMBEDDING_BACKEND: {settings.embedding_backend}")
