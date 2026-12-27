"""ShopMate AI command line.

python main.py          catalogue summary from the database
python main.py chat     chat in the terminal (no API server needed)
"""
import sys

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.database.connection import get_engine


def chat() -> None:
    from src.agent.service import ShopService

    service, session_id = ShopService.from_settings(), None
    print("Ask about products. Type 'quit' to leave.")
    while (message := input("\nYou: ").strip()).lower() not in {"quit", "exit"}:
        if message:
            reply = service.chat(message, session_id)
            session_id = reply.session_id
            print("\nShopMate:", reply.answer)
            for row in reply.comparison:
                print("  " + " | ".join(f"{k}: {v}" for k, v in row.items()))


def main() -> None:
    if sys.argv[1:] == ["chat"]:
        chat()
        return
    try:
        with get_engine().connect() as conn:
            rows = conn.execute(text(
                "SELECT c.name, COUNT(*) AS n, MIN(p.price) AS low, MAX(p.price) AS high, "
                "SUM(v.available_qty > 0) AS in_stock FROM products p "
                "JOIN categories c ON c.id = p.category_id "
                "JOIN v_product_stock v ON v.product_id = p.id GROUP BY c.id, c.name ORDER BY c.id")).all()
    except SQLAlchemyError as exc:
        sys.exit(f"Database unavailable: {getattr(exc, 'orig', exc)}")
    print(f"{'Category':18}{'Products':>9}{'In stock':>9}  Price range (INR)")
    for r in rows:
        print(f"{r.name:18}{r.n:>9}{r.in_stock:>9}  {r.low:,.0f} - {r.high:,.0f}")


if __name__ == "__main__":
    main()
