"""Hybrid search: SQL decides what is allowed, vectors decide what is relevant."""
from src.database.repository import ProductRepository
from src.models.schemas import ProductView, SearchFilters

RRF_K = 60  # standard constant for reciprocal rank fusion


class HybridRetriever:
    def __init__(self, repo: ProductRepository, index=None):
        self.repo = repo
        self.index = index  # None if the vector index is unavailable

    def search(self, query: str, filters: SearchFilters, limit: int = 5,
               sort: str = "relevance") -> list[ProductView]:
        unrestricted = filters == SearchFilters()
        if self.index is None or not query.strip():
            return self.repo.search(filters, sort="rating" if sort == "relevance" else sort, limit=limit)
        allowed = None if unrestricted else self.repo.search_ids(filters)
        if allowed == []:
            return []
        hits = self.index.search(query, product_ids=allowed, k=max(limit * 12, 60))
        semantic = list(dict.fromkeys(h["product_id"] for h in hits))  # best chunk per product
        if not semantic:
            return self.repo.search(filters, limit=limit)
        if sort != "relevance":
            # Keep the semantically closest candidates, then let SQL order them.
            candidates = set(semantic[: limit * 4])
            ordered = [i for i in self.repo.search_ids(filters, sort=sort) if i in candidates]
            return self.repo.get(ordered[:limit])
        # Fuse semantic rank with quality rank so that equally relevant items favour better reviews.
        pool = set(semantic)
        quality = [i for i in self.repo.search_ids(filters, sort="rating") if i in pool]
        score = {i: 1 / (RRF_K + r) for r, i in enumerate(semantic)}
        for rank, pid in enumerate(quality):
            score[pid] = score.get(pid, 0) + 0.5 / (RRF_K + rank)
        return self.repo.get(sorted(score, key=score.get, reverse=True)[:limit])
