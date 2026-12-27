"""Turn MySQL rows into chunked documents.

Price, rating and stock are deliberately left out: they change, so they are
always read from SQL at answer time.
"""
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.orm import Product, Review

SPLITTER = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=80)


def product_documents(product: Product, reviews: list[Review]) -> list[Document]:
    base = {"product_id": product.id, "category": product.category.name, "brand": product.brand.name}
    header = f"{product.name} ({product.category.name}, {product.brand.name})"
    specs = "; ".join(f"{s.spec_key.replace('_', ' ')}: {s.value_text} {s.unit or ''}".strip()
                      for s in product.specs)
    texts = {"description": product.description, "specifications": specs}
    if reviews:
        # Identical comments add nothing to retrieval, so keep one of each.
        unique = dict.fromkeys(f"Review ({r.rating}/5): {r.body}" for r in reviews)
        texts["reviews"] = "\n".join(unique)
    documents = []
    for kind, text in texts.items():
        for n, chunk in enumerate(SPLITTER.split_text(text)):
            # The header keeps each chunk self-describing after splitting.
            documents.append(Document(id=f"{product.id}-{kind}-{n}", page_content=f"{header}\n{chunk}",
                                      metadata=base | {"kind": kind}))
    return documents


def load_documents(engine) -> list[Document]:
    with Session(engine) as session:
        reviews: dict[int, list[Review]] = {}
        for review in session.scalars(select(Review).order_by(Review.id)):
            reviews.setdefault(review.product_id, []).append(review)
        products = session.scalars(select(Product).where(Product.is_active).order_by(Product.id)).unique()
        return [doc for p in products for doc in product_documents(p, reviews.get(p.id, []))]
