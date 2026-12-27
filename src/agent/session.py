"""Conversation memory: the requirements and products the user is talking about."""
import threading
from dataclasses import dataclass, field

from src.models.schemas import SearchFilters


@dataclass
class Turn:
    """What happened while answering one message."""
    shown_ids: list[int] = field(default_factory=list)
    is_list: bool = False          # search/comparison results, as opposed to a single lookup
    comparison: list[dict] = field(default_factory=list)
    tools_used: list[str] = field(default_factory=list)


@dataclass
class Session:
    id: str
    filters: SearchFilters = field(default_factory=SearchFilters)  # remembered requirements
    requirement: str = ""          # free text behind the current search, for vector search
    last_ids: list[int] = field(default_factory=list)
    focus_id: int | None = None    # the single product "it" refers to
    history: list[dict] = field(default_factory=list)
    known_prices: set[int] = field(default_factory=set)  # for the fabrication check
    turns: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)
