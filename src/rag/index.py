"""ChromaDB vector index. Build it with: python -m src.rag.index"""
import sys

import chromadb
from chromadb.config import Settings as ChromaSettings

from config.settings import get_settings
from src.database.connection import get_engine
from src.rag.documents import load_documents
from src.rag.embeddings import get_embedder

COLLECTION = "shopmate_products"
BATCH = 500


class IndexUnavailable(RuntimeError):
    pass


def _client(path: str | None = None):
    return chromadb.PersistentClient(path=path or get_settings().chroma_dir,
                                     settings=ChromaSettings(anonymized_telemetry=False))


def build_index(engine=None, embedder=None, path: str | None = None) -> int:
    embedder = embedder or get_embedder()
    documents = load_documents(engine or get_engine())
    client = _client(path)
    if COLLECTION in [c.name for c in client.list_collections()]:
        client.delete_collection(COLLECTION)
    collection = client.create_collection(COLLECTION, metadata={"embedder": embedder.name},
                                          configuration={"hnsw": {"space": "cosine"}},
                                          embedding_function=None)
    for start in range(0, len(documents), BATCH):
        batch = documents[start:start + BATCH]
        collection.add(ids=[d.id for d in batch], documents=[d.page_content for d in batch],
                       metadatas=[d.metadata for d in batch],
                       embeddings=embedder.embed_documents([d.page_content for d in batch]))
    return len(documents)


class VectorIndex:
    def __init__(self, embedder=None, path: str | None = None):
        self.embedder = embedder or get_embedder()
        try:
            self.collection = _client(path).get_collection(COLLECTION, embedding_function=None)
        except Exception as exc:
            raise IndexUnavailable("Vector index not built. Run: python -m src.rag.index") from exc
        built_with = (self.collection.metadata or {}).get("embedder")
        if built_with != self.embedder.name:
            raise IndexUnavailable(f"Index was built with '{built_with}' but the app is configured for "
                                   f"'{self.embedder.name}'. Rebuild: python -m src.rag.index")

    def search(self, query: str, product_ids: list[int] | None = None, kinds: list[str] | None = None,
               k: int = 20) -> list[dict]:
        """Nearest chunks, best first. product_ids restricts to SQL-approved products."""
        if product_ids is not None and not product_ids:
            return []
        clauses = []
        if product_ids is not None:
            clauses.append({"product_id": {"$in": product_ids}})
        if kinds:
            clauses.append({"kind": {"$in": kinds}})
        where = None if not clauses else clauses[0] if len(clauses) == 1 else {"$and": clauses}
        result = self.collection.query(query_embeddings=[self.embedder.embed_query(query)],
                                       n_results=k, where=where)
        return [{"text": text, "score": 1 - distance, **meta}
                for text, meta, distance in zip(result["documents"][0], result["metadatas"][0],
                                                result["distances"][0])]


def main() -> None:
    try:
        count = build_index()
    except Exception as exc:  # download, database or disk errors: show one clear line
        sys.exit(f"Index build failed: {exc}")
    print(f"Indexed {count} chunks with {get_embedder().name} into {get_settings().chroma_dir}")


if __name__ == "__main__":
    main()
