from types import SimpleNamespace

from src.evaluation.metrics import faithfulness, precision_at_k, recall_at_k, reciprocal_rank


def test_ranking_metrics():
    retrieved, relevant = [9, 2, 7, 4], {2, 4, 6}
    assert precision_at_k(retrieved, relevant, 4) == 0.5
    assert recall_at_k(retrieved, relevant, 4) == 2 / 3
    assert reciprocal_rank(retrieved, relevant) == 0.5
    assert reciprocal_rank([1], relevant) == 0


def test_faithfulness_catches_invented_price():
    product = SimpleNamespace(code="LAP-001", price=100.0, mrp=120.0, rating=4.5)
    assert faithfulness("LAP-001 costs ₹100, rated 4.5/5", [product]) == 1
    assert faithfulness("LAP-001 costs ₹90", [product]) == 0.5
    assert faithfulness("No claims here", [product]) is None
