from src.models.schemas import SearchFilters
from src.rag.pipeline import NOT_AVAILABLE, RagPipeline
from src.rag.retriever import HybridRetriever
from tests.fakes import scripted


def test_hybrid_respects_sql_filters(repo, index):
    f = SearchFilters(category="Headphones", max_price=5000, in_stock=True)
    for sort in ("relevance", "price_asc"):
        results = HybridRetriever(repo, index).search("for gym workouts", f, sort=sort)
        assert results
        assert all(p.category == "Headphones" and p.price <= 5000 and p.available_qty > 0 for p in results)


def test_hybrid_impossible_filter_returns_nothing(repo, index):
    assert HybridRetriever(repo, index).search("laptop", SearchFilters(category="Laptops", max_price=100)) == []


def test_works_without_index(repo):
    assert HybridRetriever(repo, None).search("laptop", SearchFilters(category="Laptops"))


def test_llm_gets_live_facts_and_context(repo, index):
    llm = scripted("grounded answer")
    pid = repo.ids_for_codes(["LAP-001"])["LAP-001"]
    result = RagPipeline(repo, index, llm).answer("How is the battery?", [pid])
    prompt = llm.seen[0][-1].content
    assert result["answer"] == "grounded answer" and "LIVE FACTS" in prompt and "LAP-001" in prompt


def test_unknown_topic_is_admitted(repo, index):
    pid = repo.ids_for_codes(["LAP-001"])["LAP-001"]
    llm = scripted("should not be called")
    assert RagPipeline(repo, index, llm).answer("What is the warranty?", [pid])["answer"] == NOT_AVAILABLE
    assert llm.seen == []


def test_offline_answer_quotes_database(repo, index):
    product = repo.get([1])[0]
    answer = RagPipeline(repo, index).answer("tell me about it", [1])["answer"]
    assert product.name in answer and f"₹{product.price:,.0f}" in answer
