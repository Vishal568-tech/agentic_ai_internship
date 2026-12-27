"""All SQL lives here. Values are always bound parameters, never string-formatted."""
from collections.abc import Sequence

from sqlalchemy import Engine, case, exists, func, select
from sqlalchemy.orm import Session

from src.database.connection import get_engine
from src.models.orm import (Brand, Category, Product, ProductStock, Review, Specification,
                            UserPreference)
from src.models.schemas import ProductView, SearchFilters, SpecFilter

# A product with few reviews is pulled towards the prior, so one 5-star review
# does not outrank forty reviews averaging 4.6.
PRIOR_RATING, PRIOR_WEIGHT = 3.8, 5


def weighted_rating():
    n = Product.review_count
    return (func.coalesce(Product.avg_rating, PRIOR_RATING) * n + PRIOR_RATING * PRIOR_WEIGHT) / (n + PRIOR_WEIGHT)


def _view(product: Product, qty: int) -> ProductView:
    specs = {s.spec_key: f"{s.value_text}{' ' + s.unit if s.unit else ''}" for s in product.specs}
    return ProductView(
        id=product.id, code=product.sku.replace("-0", "-", 1), name=product.name,
        brand=product.brand.name, category=product.category.name, price=float(product.price),
        mrp=float(product.mrp),
        rating=None if product.avg_rating is None else float(product.avg_rating),
        review_count=product.review_count, available_qty=int(qty), specs=specs,
        description=product.description, image_url=product.image_url)


class ProductRepository:
    def __init__(self, engine: Engine | None = None):
        self.engine = engine or get_engine()

    # ---- search -------------------------------------------------------
    @staticmethod
    def _spec_condition(spec: SpecFilter):
        cond = [Specification.product_id == Product.id, Specification.spec_key == spec.key]
        if isinstance(spec.value, str):
            cond.append(Specification.value_text == spec.value)
        elif spec.op == ">=":
            cond.append(Specification.value_num >= spec.value)
        elif spec.op == "<=":
            cond.append(Specification.value_num <= spec.value)
        else:
            cond.append(Specification.value_num == spec.value)
        return exists().where(*cond).correlate(Product)

    def _filtered(self, stmt, f: SearchFilters):
        stmt = stmt.where(Product.is_active)
        if f.category:
            stmt = stmt.where(Product.category.has(Category.name == f.category))
        if f.brands:
            stmt = stmt.where(Product.brand.has(Brand.name.in_(f.brands)))
        if f.exclude_brands:
            stmt = stmt.where(~Product.brand.has(Brand.name.in_(f.exclude_brands)))
        if f.min_price is not None:
            stmt = stmt.where(Product.price >= f.min_price)
        if f.max_price is not None:
            stmt = stmt.where(Product.price <= f.max_price)
        if f.min_rating is not None:
            stmt = stmt.where(Product.avg_rating >= f.min_rating)  # unrated are excluded
        if f.in_stock:
            stmt = stmt.where(exists().where(ProductStock.product_id == Product.id,
                                             ProductStock.available_qty > 0))
        for spec in f.specs:
            stmt = stmt.where(self._spec_condition(spec))
        return stmt

    def search_ids(self, f: SearchFilters, sort: str = "rating", limit: int | None = None,
                   sort_spec: tuple[str, bool] | None = None) -> list[int]:
        """sort_spec = (spec_key, descending) sorts by a numeric specification."""
        stmt = self._filtered(select(Product.id), f)
        if sort_spec:
            key, descending = sort_spec
            stmt = stmt.join(Specification, (Specification.product_id == Product.id)
                             & (Specification.spec_key == key))
            column = Specification.value_num
            stmt = stmt.order_by(column.desc() if descending else column.asc(),
                                 weighted_rating().desc(), Product.price)
        elif sort == "price_asc":
            stmt = stmt.order_by(Product.price)
        elif sort == "price_desc":
            stmt = stmt.order_by(Product.price.desc())
        elif sort == "value":
            category_avg = select(Product.category_id.label("cid"), func.avg(Product.price).label("avg_price")) \
                .group_by(Product.category_id).subquery()
            stmt = stmt.join(category_avg, category_avg.c.cid == Product.category_id)
            stmt = stmt.order_by((weighted_rating() / func.sqrt(Product.price / category_avg.c.avg_price)).desc())
        else:
            stmt = stmt.order_by(weighted_rating().desc(), Product.price)
        stmt = stmt.order_by(Product.id)
        if limit:
            stmt = stmt.limit(limit)
        with Session(self.engine) as session:
            return list(session.scalars(stmt))

    def search(self, f: SearchFilters, sort: str = "rating", limit: int = 5,
               sort_spec: tuple[str, bool] | None = None) -> list[ProductView]:
        return self.get(self.search_ids(f, sort, limit, sort_spec))

    def count(self, f: SearchFilters) -> int:
        with Session(self.engine) as session:
            return session.scalar(self._filtered(select(func.count(Product.id)), f))

    # ---- lookup -------------------------------------------------------
    def get(self, ids: Sequence[int]) -> list[ProductView]:
        """Fetch fresh rows, keeping the order of ids. Unknown ids are skipped."""
        if not ids:
            return []
        stmt = select(Product, func.coalesce(ProductStock.available_qty, 0)) \
            .outerjoin(ProductStock, ProductStock.product_id == Product.id) \
            .where(Product.id.in_(ids), Product.is_active)
        with Session(self.engine) as session:
            found = {p.id: _view(p, q) for p, q in session.execute(stmt).unique()}
        return [found[i] for i in ids if i in found]

    def ids_for_codes(self, codes: Sequence[str]) -> dict[str, int]:
        """Map short codes such as LAP-001 (or SKUs such as LAP-0001) to product ids."""
        skus = {}
        for code in codes:
            prefix, _, number = code.upper().partition("-")
            if number.isdigit():
                skus[f"{prefix}-{int(number):04d}"] = code
        with Session(self.engine) as session:
            rows = session.execute(select(Product.sku, Product.id).where(Product.sku.in_(list(skus))))
            return {skus[sku]: pid for sku, pid in rows}

    def stock_by_warehouse(self, product_id: int) -> dict[str, int]:
        from sqlalchemy import text
        with self.engine.connect() as conn:
            rows = conn.execute(text("SELECT warehouse, quantity - reserved FROM inventory "
                                     "WHERE product_id = :pid ORDER BY warehouse"), {"pid": product_id})
            return {w: int(q) for w, q in rows}

    def reviews(self, product_id: int, limit: int | None = None) -> list[Review]:
        stmt = select(Review).where(Review.product_id == product_id) \
            .order_by(Review.created_at.desc(), Review.id).limit(limit)
        with Session(self.engine) as session:
            return list(session.scalars(stmt))

    def rating_breakdown(self, product_id: int) -> dict[int, int]:
        stmt = select(Review.rating, func.count(), func.sum(case((Review.verified, 1), else_=0))) \
            .where(Review.product_id == product_id).group_by(Review.rating)
        with Session(self.engine) as session:
            return {rating: count for rating, count, _ in session.execute(stmt)}

    def categories(self) -> list[str]:
        with Session(self.engine) as session:
            return list(session.scalars(select(Category.name).order_by(Category.id)))

    def brands(self) -> list[str]:
        with Session(self.engine) as session:
            return list(session.scalars(select(Brand.name).order_by(Brand.name)))

    def preferences(self, user_id: int) -> dict[str, str]:
        stmt = select(UserPreference).where(UserPreference.user_id == user_id)
        with Session(self.engine) as session:
            return {p.pref_key: p.pref_value for p in session.scalars(stmt)}
