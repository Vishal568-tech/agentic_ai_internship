"""SQLAlchemy engine factory shared by all phases."""
from functools import lru_cache

from sqlalchemy import Engine, create_engine

from config.settings import get_settings


@lru_cache
def get_engine() -> Engine:
    # pool_pre_ping replaces connections that MySQL has silently closed.
    return create_engine(get_settings().database_url(), pool_pre_ping=True, pool_recycle=3600)
