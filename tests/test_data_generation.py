"""Checks on the generated data. No database needed."""
import pytest

from src.database.generate_data import generate


@pytest.fixture(scope="module")
def data():
    return generate()


def test_volume(data):
    assert len(data["products"]) >= 1000
    assert len(data["categories"]) >= 8


def test_reproducible(data):
    again = generate()
    for name, frame in data.items():
        assert frame.equals(again[name]), name


def test_unique_keys_and_references(data):
    products = data["products"]
    assert products["sku"].is_unique and products["name"].is_unique
    for table in ("product_specifications", "reviews", "inventory"):
        assert set(data[table]["product_id"]) <= set(products["id"])


def test_prices_and_stock_are_valid(data):
    assert (data["products"]["price"] > 0).all()
    assert (data["products"]["mrp"] >= data["products"]["price"]).all()
    inventory = data["inventory"]
    assert ((inventory["reserved"] >= 0) & (inventory["reserved"] <= inventory["quantity"])).all()


def test_cached_ratings_match_reviews(data):
    actual = data["reviews"].groupby("product_id")["rating"].mean().round(2)
    cached = data["products"].set_index("id")["avg_rating"].dropna()
    assert (cached - actual).abs().max() < 0.006
    assert set(cached.index) == set(actual.index)


def test_demo_conversation_is_possible(data):
    """'A laptop under Rs 60,000' must have several in-range options."""
    products = data["products"]
    laptops = data["categories"].query("name == 'Laptops'")["id"].iloc[0]
    assert len(products.query("category_id == @laptops and price <= 60000")) >= 20
