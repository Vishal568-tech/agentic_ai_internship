"""Evaluation metrics. Pure functions, so they can be tested by hand."""
import re


def precision_at_k(retrieved: list, relevant: set, k: int) -> float:
    return sum(item in relevant for item in retrieved[:k]) / k


def recall_at_k(retrieved: list, relevant: set, k: int) -> float:
    return sum(item in relevant for item in retrieved[:k]) / len(relevant) if relevant else 0.0


def reciprocal_rank(retrieved: list, relevant: set) -> float:
    return next((1 / rank for rank, item in enumerate(retrieved, 1) if item in relevant), 0.0)


MONEY = re.compile(r"(?:₹|\bRs\.?|\bINR)\s*([\d,]*\d)")
RATING = re.compile(r"\b([0-5](?:\.\d+)?)/5\b")


def faithfulness(answer: str, products: list) -> float | None:
    """Share of checkable claims (product codes, prices, ratings) backed by the given products.

    Returns None if the answer makes no checkable claim. It does not judge free-text claims.
    """
    codes = {p.code for p in products}
    prices = {round(v) for p in products for v in (p.price, p.mrp)}
    ratings = {float(p.rating) for p in products if p.rating is not None}
    ratings |= {float(n) for n in range(1, 6)}  # individual review stars
    claims = [c.upper() in codes for c in re.findall(r"\b[A-Z]{3}-\d{3}\b", answer)]
    claims += [int(m.replace(",", "")) in prices for m in MONEY.findall(answer)]
    claims += [float(m) in ratings for m in RATING.findall(answer)]
    return sum(claims) / len(claims) if claims else None
