"""Create the schema and load the CSV files into MySQL in one transaction.

Run: python -m src.database.load_data           (refuses to overwrite existing data)
     python -m src.database.load_data --reset   (drops ShopMate tables first)
"""
import argparse
import sys

import pandas as pd
from sqlalchemy import Engine, MetaData, Table, func, inspect, insert, select, text
from sqlalchemy.exc import SQLAlchemyError

from config.settings import ROOT
from src.database.connection import get_engine

TABLES = ["categories", "brands", "products", "product_specifications", "reviews",
          "inventory", "users", "user_preferences"]


def run_schema(engine: Engine) -> None:
    sql = (ROOT / "database" / "schema.sql").read_text()
    lines = [line for line in sql.splitlines() if not line.strip().startswith("--")]
    with engine.begin() as conn:
        for statement in "\n".join(lines).split(";"):
            if statement.strip():
                conn.exec_driver_sql(statement)


def drop_all(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(text("DROP VIEW IF EXISTS v_product_stock"))
        for table in reversed(TABLES):
            conn.execute(text(f"DROP TABLE IF EXISTS {table}"))


def load(engine: Engine, reset: bool = False) -> dict[str, int]:
    missing = [t for t in TABLES if not (ROOT / "data" / f"{t}.csv").exists()]
    if missing:
        raise FileNotFoundError("CSV files missing. Run: python -m src.database.generate_data")
    if reset:
        drop_all(engine)
    run_schema(engine)

    metadata = MetaData()
    counts = {}
    with engine.begin() as conn:  # all rows are committed together or not at all
        for name in TABLES:
            table = Table(name, metadata, autoload_with=conn)
            if conn.scalar(select(func.count()).select_from(table)):
                raise RuntimeError(f"Table '{name}' already has data. Use --reset to reload.")
            # keep_default_na=False: the text "None" (water resistance) must not become NULL.
            frame = pd.read_csv(ROOT / "data" / f"{name}.csv", keep_default_na=False,
                                na_values=[""], dtype={"value_text": str, "pref_value": str})
            frame = frame.astype(object).where(frame.notna(), None)
            records = frame.to_dict("records")
            for start in range(0, len(records), 1000):
                conn.execute(insert(table), records[start:start + 1000])
            counts[name] = len(records)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="drop existing ShopMate tables first")
    parser.add_argument("--if-empty", action="store_true", help="do nothing if products are already loaded")
    args = parser.parse_args()
    try:
        engine = get_engine()
        if args.if_empty and inspect(engine).has_table("products"):
            with engine.connect() as conn:
                if conn.scalar(text("SELECT COUNT(*) FROM products")):
                    print("Data already loaded.")
                    return
        counts = load(engine, reset=args.reset)
    except (SQLAlchemyError, FileNotFoundError, RuntimeError) as exc:
        sys.exit(f"Load failed: {getattr(exc, 'orig', exc)}")
    for name, count in counts.items():
        print(f"{name:24} {count:>6} rows loaded")
    print(f"Tables present: {len(inspect(engine).get_table_names())}")


if __name__ == "__main__":
    main()
