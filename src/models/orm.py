"""SQLAlchemy 2.0 typed models mirroring database/schema.sql."""
from datetime import date
from decimal import Decimal

from sqlalchemy import JSON, Date, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(String(255))


class Brand(Base):
    __tablename__ = "brands"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))


class Specification(Base):
    __tablename__ = "product_specifications"
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    spec_key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value_text: Mapped[str] = mapped_column(String(120))
    value_num: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    unit: Mapped[str | None] = mapped_column(String(20))


class Review(Base):
    __tablename__ = "reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    reviewer_name: Mapped[str] = mapped_column(String(80))
    rating: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(Text)
    verified: Mapped[bool]
    created_at: Mapped[date] = mapped_column(Date)


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String(160))
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id"))
    description: Mapped[str] = mapped_column(Text)
    features: Mapped[list] = mapped_column(JSON)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    mrp: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    avg_rating: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))
    review_count: Mapped[int]
    image_url: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool]

    category: Mapped[Category] = relationship(lazy="joined")
    brand: Mapped[Brand] = relationship(lazy="joined")
    specs: Mapped[list[Specification]] = relationship(lazy="selectin")


class ProductStock(Base):
    """Read-only view."""
    __tablename__ = "v_product_stock"
    product_id: Mapped[int] = mapped_column(primary_key=True)
    available_qty: Mapped[int]


class UserPreference(Base):
    __tablename__ = "user_preferences"
    user_id: Mapped[int] = mapped_column(primary_key=True)
    pref_key: Mapped[str] = mapped_column(String(50), primary_key=True)
    pref_value: Mapped[str] = mapped_column(String(120))
