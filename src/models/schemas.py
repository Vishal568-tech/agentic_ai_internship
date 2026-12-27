"""Validated data passed between layers (and accepted from the API and the LLM)."""
from typing import Literal

from pydantic import BaseModel, Field

SortBy = Literal["relevance", "price_asc", "price_desc", "rating", "value"]


class SpecFilter(BaseModel):
    key: str = Field(description="Specification key, e.g. ram_gb, battery_hours, noise_cancelling")
    op: Literal[">=", "<=", "="] = "="
    value: float | str


class SearchFilters(BaseModel):
    category: str | None = None
    brands: list[str] = Field(default_factory=list)
    exclude_brands: list[str] = Field(default_factory=list)
    min_price: float | None = Field(default=None, ge=0)
    max_price: float | None = Field(default=None, ge=0)
    min_rating: float | None = Field(default=None, ge=0, le=5)
    in_stock: bool = False
    specs: list[SpecFilter] = Field(default_factory=list)


class ProductView(BaseModel):
    id: int
    code: str
    name: str
    brand: str
    category: str
    price: float
    mrp: float
    rating: float | None
    review_count: int
    available_qty: int
    specs: dict[str, str]
    description: str
    image_url: str | None

    def facts(self) -> dict:
        """Compact form given to the LLM."""
        return self.model_dump(exclude={"id", "description", "image_url", "mrp"}) | {
            "stock": "in stock" if self.available_qty > 0 else "out of stock"}
