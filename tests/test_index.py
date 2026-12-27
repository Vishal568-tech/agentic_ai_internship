import pytest

from src.rag.embeddings import HashingEmbedder
from src.rag.index import IndexUnavailable, VectorIndex


def test_search_respects_id_restriction(repo, index):
    ids = list(repo.ids_for_codes(["LAP-001", "LAP-002"]).values())
    hits = index.search("battery life", product_ids=ids, k=10)
    assert hits and {h["product_id"] for h in hits} <= set(ids)
    assert index.search("anything", product_ids=[]) == []


def test_relevant_category_first(index):
    assert index.search("running shoes for trail terrain", k=3)[0]["category"] == "Running Shoes"


def test_no_price_or_stock_in_index(index):
    text = " ".join(h["text"].lower() for h in index.search("laptop", k=50))
    assert "₹" not in text and "in stock" not in text


def test_missing_index(tmp_path):
    with pytest.raises(IndexUnavailable):
        VectorIndex(HashingEmbedder(), str(tmp_path))
