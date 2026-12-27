"""The seven shopping tools. Plain Python, used by both the LLM agent and offline mode."""
import math
from collections import Counter

from src.agent.session import Session, Turn
from src.database.repository import PRIOR_RATING, PRIOR_WEIGHT, ProductRepository
from src.models.schemas import ProductView, SearchFilters
from src.rag.pipeline import RagPipeline
from src.rag.retriever import HybridRetriever

OPENERS = {"Very pleased.", "Mostly satisfied.", "Mixed experience.", "Not what I hoped for.", "Poor experience."}


class Toolbox:
    def __init__(self, repo: ProductRepository, retriever: HybridRetriever, rag: RagPipeline,
                 session: Session, ui_filters: SearchFilters | None = None):
        self.repo, self.retriever, self.rag = repo, retriever, rag
        self.session, self.ui = session, ui_filters or SearchFilters()
        self.turn = Turn()

    # ---- helpers ------------------------------------------------------
    def enforce(self, filters: SearchFilters | None) -> SearchFilters:
        """Sidebar filters always win over what was typed or what the LLM chose."""
        merged = (filters or SearchFilters()).model_copy(deep=True)
        for name in ("category", "brands", "min_price", "max_price", "min_rating"):
            value = getattr(self.ui, name)
            if value not in (None, []):
                setattr(merged, name, value)
        merged.in_stock = merged.in_stock or self.ui.in_stock
        return merged

    def remember(self, products: list[ProductView], show: bool = True) -> None:
        for p in products:
            self.session.known_prices |= {round(p.price), round(p.mrp)}
        if show and products:
            self.turn.shown_ids = [p.id for p in products]

    def resolve(self, codes: list[str]) -> list[int]:
        found = self.repo.ids_for_codes(codes)
        return [found[c] for c in codes if c in found]

    def _result(self, tool: str, products: list[ProductView]) -> dict:
        self.turn.tools_used.append(tool)
        self.turn.is_list = True
        self.remember(products)
        if not products:
            return {"products": [], "note": "No product matches these requirements."}
        return {"products": [p.facts() for p in products]}

    @staticmethod
    def _in_stock_first(products):
        return sorted(products, key=lambda p: p.available_qty == 0)

    # ---- 1-3: search and recommendation -------------------------------
    def search_products(self, filters: SearchFilters, sort: str = "rating", limit: int = 5,
                        sort_spec: tuple[str, bool] | None = None) -> dict:
        filters = self.enforce(filters)
        self.session.filters = filters
        return self._result("product_search", self.repo.search(filters, sort, limit, sort_spec))

    def semantic_search(self, requirement: str, filters: SearchFilters | None = None, limit: int = 5) -> dict:
        filters = self.enforce(filters)
        self.session.filters, self.session.requirement = filters, requirement
        products = self.retriever.search(requirement, filters, limit)
        return self._result("semantic_search", self._in_stock_first(products))

    def recommend_products(self, requirement: str, filters: SearchFilters | None = None,
                           priority_spec: str | None = None, higher_is_better: bool = True,
                           limit: int = 4) -> dict:
        filters = self.enforce(filters)
        self.session.filters, self.session.requirement = filters, requirement
        if priority_spec:
            # Among well-reviewed matches, rank by the specification the user cares about.
            solid = filters.model_copy(update={"min_rating": filters.min_rating or 3.5})
            products = self.repo.search(solid, limit=limit, sort_spec=(priority_spec, higher_is_better))
        else:
            products = self.retriever.search(requirement, filters, limit)
        return self._result("product_recommendation", self._in_stock_first(products))

    # ---- 4: comparison ------------------------------------------------
    def compare_products(self, product_ids: list[int]) -> dict:
        self.turn.tools_used.append("product_comparison")
        products = self.repo.get(product_ids[:4])
        if len(products) < 2:
            return {"error": "Comparison needs at least two known products."}
        self.remember(products)
        self.turn.is_list = True
        mean_price = sum(p.price for p in products) / len(products)
        same_category = len({p.category for p in products}) == 1
        spec_keys = list(dict.fromkeys(k for p in products for k in p.specs))
        columns = []
        for p in products:
            themes = self._themes(p.id)
            column = {"Product": p.name, "Price (₹)": f"{p.price:,.0f}",
                      "Discount": f"{(1 - p.price / p.mrp):.0%}",
                      "Rating": f"{p.rating}/5 ({p.review_count})" if p.rating else "No reviews",
                      "In stock": str(p.available_qty) if p.available_qty else "Out of stock"}
            column |= {k.replace("_", " ").title(): p.specs.get(k, "Not available") for k in spec_keys}
            column["Top praise"] = next(iter(themes["praise"]), "Not available")
            column["Top complaint"] = next(iter(themes["complaints"]), "Not available")
            weighted = ((p.rating or PRIOR_RATING) * p.review_count + PRIOR_RATING * PRIOR_WEIGHT) \
                / (p.review_count + PRIOR_WEIGHT)
            column["Value score"] = round(weighted / math.sqrt(p.price / mean_price), 2) if same_category else "n/a"
            columns.append(column)
        self.turn.comparison = columns
        return {"comparison": columns,
                "value_score_meaning": "review rating adjusted for price; higher is better value"}

    # ---- 5: inventory -------------------------------------------------
    def check_inventory(self, product_ids: list[int]) -> dict:
        self.turn.tools_used.append("inventory_check")
        products = self.repo.get(product_ids[:5])
        self.remember(products)
        return {"inventory": [{"code": p.code, "name": p.name, "available": p.available_qty,
                               "by_warehouse": self.repo.stock_by_warehouse(p.id)} for p in products]}

    # ---- 6: reviews ---------------------------------------------------
    def _themes(self, product_id: int) -> dict:
        praise, complaints = Counter(), Counter()
        for review in self.repo.reviews(product_id):
            main, _, other = review.body.partition("On the other hand:")
            good = review.rating >= 4
            for text, bucket in ((main, praise if good else complaints), (other, complaints if good else praise)):
                for sentence in text.split("."):
                    sentence = sentence.strip() + "."
                    if len(sentence) > 1 and sentence not in OPENERS:
                        bucket[sentence] += 1
        return {"praise": dict(praise.most_common(3)), "complaints": dict(complaints.most_common(3))}

    def analyze_reviews(self, product_id: int) -> dict:
        self.turn.tools_used.append("review_analysis")
        products = self.repo.get([product_id])
        if not products:
            return {"error": "Unknown product."}
        p = products[0]
        self.remember(products)
        if not p.review_count:
            return {"code": p.code, "name": p.name, "note": "No customer reviews are available."}
        return {"code": p.code, "name": p.name, "average": p.rating, "count": p.review_count,
                "by_stars": self.repo.rating_breakdown(p.id), **self._themes(p.id)}

    # ---- 7: RAG -------------------------------------------------------
    def answer_question(self, question: str, product_ids: list[int] | None = None) -> dict:
        self.turn.tools_used.append("rag_qa")
        result = self.rag.answer(question, product_ids or None)
        self.remember(self.repo.get(result["product_ids"]))
        return result
