"""Integration checks against a loaded MySQL database. Skipped if it is unreachable."""
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError

from src.database.connection import get_engine


@pytest.fixture(scope="module")
def conn():
    try:
        connection = get_engine().connect()
    except OperationalError as exc:
        pytest.skip(f"MySQL not available: {exc.orig}")
    with connection:
        yield connection


def scalar(conn, sql):
    return conn.execute(text(sql)).scalar_one()


def test_products_loaded(conn):
    assert scalar(conn, "SELECT COUNT(*) FROM products") >= 1000


def test_stock_view_covers_every_product(conn):
    assert scalar(conn, "SELECT COUNT(*) FROM v_product_stock") == scalar(conn, "SELECT COUNT(*) FROM products")
    assert scalar(conn, "SELECT MIN(available_qty) FROM v_product_stock") == 0


def test_cached_ratings_match_reviews(conn):
    mismatches = """
        SELECT COUNT(*) FROM products p
        LEFT JOIN (SELECT product_id, AVG(rating) a, COUNT(*) c FROM reviews GROUP BY product_id) r
               ON r.product_id = p.id
        WHERE p.review_count <> COALESCE(r.c, 0)
           OR (p.avg_rating IS NULL) <> (r.a IS NULL)
           OR ABS(p.avg_rating - r.a) > 0.006"""
    assert scalar(conn, mismatches) == 0


def test_text_none_is_not_null(conn):
    assert scalar(conn, "SELECT COUNT(*) FROM product_specifications "
                        "WHERE spec_key='water_resistance' AND value_text='None'") > 0


def test_constraints_reject_bad_data(conn):
    with pytest.raises(DBAPIError):
        conn.execute(text("UPDATE inventory SET quantity = -1 LIMIT 1"))
    conn.rollback()


def test_hybrid_ready_query(conn):
    """The SQL filtering that Phase 2 builds on: price, spec and stock together."""
    rows = conn.execute(text("""
        SELECT p.name, p.price, s.value_num AS battery, v.available_qty
        FROM products p
        JOIN categories c ON c.id = p.category_id AND c.name = 'Laptops'
        JOIN product_specifications s ON s.product_id = p.id AND s.spec_key = 'battery_hours'
        JOIN v_product_stock v ON v.product_id = p.id AND v.available_qty > 0
        WHERE p.price <= 60000
        ORDER BY s.value_num DESC, p.price LIMIT 5""")).all()
    assert len(rows) == 5
    assert all(r.price <= 60000 and r.available_qty > 0 for r in rows)
