import pytest
from sqlalchemy.exc import OperationalError

from src.database.connection import get_engine
from src.database.repository import ProductRepository


@pytest.fixture(scope="session")
def repo():
    try:
        with get_engine().connect():
            pass
    except OperationalError as exc:
        pytest.skip(f"MySQL not available: {exc.orig}")
    return ProductRepository()


@pytest.fixture(scope="session")
def index(repo, tmp_path_factory):
    """A real Chroma index built from the database, using the offline embedder."""
    from src.rag.embeddings import HashingEmbedder
    from src.rag.index import VectorIndex, build_index

    path = str(tmp_path_factory.mktemp("chroma"))
    build_index(repo.engine, HashingEmbedder(), path)
    return VectorIndex(HashingEmbedder(), path)
