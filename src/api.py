"""FastAPI backend. Run: uvicorn src.api:app --port 8000"""
import logging
import os
from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError

from src.agent.service import ChatReply, ShopService
from src.models.schemas import ProductView, SearchFilters, SortBy

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="ShopMate AI")

_default_origins = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"
_cors_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", _default_origins).split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@lru_cache
def get_service() -> ShopService:
    return ShopService.from_settings()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    session_id: str | None = Field(default=None, max_length=64)
    filters: SearchFilters | None = None


@app.exception_handler(SQLAlchemyError)
def database_error(request, exc):
    logging.error("Database error: %s", exc)
    return JSONResponse(status_code=503, content={"detail": "Database unavailable"})


@app.get("/health")
def health(service: ShopService = Depends(get_service)):
    service.repo.categories()
    return {"status": "ok", "llm": service.llm is not None, "vector_search": service.retriever.index is not None}


@app.get("/meta")
def meta(service: ShopService = Depends(get_service)):
    return {"categories": service.repo.categories(), "brands": service.repo.brands()}


@app.get("/products", response_model=list[ProductView])
def products(category: str | None = None, brand: list[str] = Query(default=[]),
             min_price: float | None = Query(None, ge=0), max_price: float | None = Query(None, ge=0),
             min_rating: float | None = Query(None, ge=0, le=5), in_stock: bool = False,
             q: str = "", sort: SortBy = "relevance", limit: int = Query(10, ge=1, le=50),
             service: ShopService = Depends(get_service)):
    filters = SearchFilters(category=category, brands=brand, min_price=min_price, max_price=max_price,
                            min_rating=min_rating, in_stock=in_stock)
    return service.retriever.search(q, filters, limit, sort)


@app.get("/products/{product_id}", response_model=ProductView)
def product(product_id: int, service: ShopService = Depends(get_service)):
    found = service.repo.get([product_id])
    if not found:
        raise HTTPException(404, "Product not found")
    return found[0]


@app.post("/chat", response_model=ChatReply)
def chat(request: ChatRequest, service: ShopService = Depends(get_service)):
    return service.chat(request.message, request.session_id, request.filters)
