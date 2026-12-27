"""One entry point for chat: picks LLM or offline mode, keeps memory, handles failures."""
import logging
import re
import uuid
from collections import OrderedDict

from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from src.agent import llm_agent, offline
from src.agent.parser import parse
from src.agent.session import Session
from src.database.repository import ProductRepository
from src.models.schemas import ProductView, SearchFilters
from src.rag.pipeline import RagPipeline
from src.rag.retriever import HybridRetriever
from src.tools.toolbox import Toolbox

log = logging.getLogger("shopmate")
MAX_SESSIONS, MAX_LLM_TURNS = 500, 20
MONEY_IN_ANSWER = re.compile(r"(?:₹|\bRs\.?|\bINR)\s*([\d,]+)")


class ChatReply(BaseModel):
    session_id: str
    answer: str
    products: list[ProductView] = []
    comparison: list[dict] = []
    tools_used: list[str] = []
    mode: str
    notices: list[str] = []


class ShopService:
    def __init__(self, repo: ProductRepository | None = None, index=None, llm=None,
                 notices: list[str] | None = None):
        self.repo = repo or ProductRepository()
        self.llm = llm
        self.retriever = HybridRetriever(self.repo, index)
        self.rag = RagPipeline(self.repo, index, llm)
        self.checkpointer = InMemorySaver()
        self.sessions: OrderedDict[str, Session] = OrderedDict()
        self.startup_notices = notices or []

    @classmethod
    def from_settings(cls) -> "ShopService":
        from src.rag.index import VectorIndex
        from src.rag.llm import get_llm

        notices, index, llm = [], None, None
        try:
            index = VectorIndex()
        except Exception as exc:
            log.warning("Vector search disabled: %s", exc)
            notices.append("Semantic search is unavailable; using database search only.")
        try:
            llm = get_llm()
        except Exception as exc:
            log.warning("LLM disabled: %s", exc)
        if llm is None:
            notices.append("Offline mode: no LLM key, so replies are rule-based.")
        return cls(index=index, llm=llm, notices=notices)

    def session(self, session_id: str | None) -> Session:
        session_id = session_id or uuid.uuid4().hex
        session = self.sessions.setdefault(session_id, Session(id=session_id))
        self.sessions.move_to_end(session_id)
        while len(self.sessions) > MAX_SESSIONS:
            old, _ = self.sessions.popitem(last=False)
            self.checkpointer.delete_thread(old)
        return session

    def _toolbox(self, session: Session, ui: SearchFilters | None) -> Toolbox:
        return Toolbox(self.repo, self.retriever, self.rag, session, ui)

    def chat(self, message: str, session_id: str | None = None, ui_filters: SearchFilters | None = None) -> ChatReply:
        session = self.session(session_id)
        with session.lock:
            notices = list(self.startup_notices)
            mode = "llm" if self.llm else "offline"
            try:
                box = self._toolbox(session, ui_filters)
                if self.llm:
                    try:
                        answer = self._llm_turn(box, message, notices)
                    except SQLAlchemyError:
                        raise
                    except Exception:
                        log.exception("LLM call failed")
                        self.checkpointer.delete_thread(session.id)  # may hold a half-finished tool call
                        notices.append("The AI service failed, so this reply was produced offline.")
                        mode = "offline"
                        rag, box = self.rag, self._toolbox(session, ui_filters)
                        box.rag = RagPipeline(rag.repo, rag.index, None)
                        answer = offline.respond(box, message)
                else:
                    answer = offline.respond(box, message)
                products = self.repo.get(box.turn.shown_ids)  # cards always come from the database
            except SQLAlchemyError:
                log.exception("Database error")
                return ChatReply(session_id=session.id, mode=mode,
                                 answer="The product database is unavailable right now, so I can't answer reliably.")
            ids = [p.id for p in products]
            if ids and (box.turn.is_list or not session.last_ids):
                session.last_ids = ids
                if session.focus_id not in ids:
                    session.focus_id = None
            elif len(ids) == 1:
                session.focus_id = ids[0]
            session.history += [{"role": "user", "content": message}, {"role": "assistant", "content": answer}]
            return ChatReply(session_id=session.id, answer=answer, products=products, mode=mode,
                             comparison=box.turn.comparison, tools_used=box.turn.tools_used, notices=notices)

    def _llm_turn(self, box: Toolbox, message: str, notices: list[str]) -> str:
        session = box.session
        session.turns += 1
        if session.turns % MAX_LLM_TURNS == 0:  # bound prompt size; filters survive in the session
            self.checkpointer.delete_thread(session.id)
        answer = llm_agent.respond(box, message, self.llm, self.checkpointer)
        typed = parse(message, []).filters
        allowed = session.known_prices | {round(v) for v in (typed.min_price, typed.max_price) if v} \
            | {round(v) for v in (session.filters.min_price, session.filters.max_price) if v is not None}
        quoted = {int(m.replace(",", "")) for m in MONEY_IN_ANSWER.findall(answer) if m.strip(",")}
        if quoted - allowed:
            notices.append("Some amounts in this reply could not be verified. Trust the prices on the product cards.")
        return answer
