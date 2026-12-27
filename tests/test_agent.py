import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from src.agent.parser import parse
from src.agent.service import ShopService
from src.api import app, get_service
from src.models.schemas import SearchFilters
from tests.fakes import broken, scripted

BRANDS = ["Aerion", "Novatek"]


@pytest.mark.parametrize("message,expected", [
    ("laptop under ₹60,000", {"category": "Laptops", "max_price": 60000}),
    ("phones between 15k and 25k", {"category": "Smartphones", "min_price": 15000, "max_price": 25000}),
    ("TV below 1.5 lakh rated above 4", {"category": "Televisions", "max_price": 150000, "min_rating": 4}),
    ("headphones with battery over 30 hours", {"category": "Headphones", "min_price": None}),
    ("laptops not from Aerion", {"exclude_brands": ["Aerion"], "brands": []}),
])
def test_parser(message, expected):
    filters = parse(message, BRANDS).filters.model_dump()
    assert {k: filters[k] for k in expected} == expected


def test_parser_specs():
    specs = {s.key: s.value for s in parse("laptop with 16GB RAM and 1TB SSD", BRANDS).filters.specs}
    assert specs == {"ram_gb": 16, "storage_gb": 1024}


def test_demo_conversation_keeps_requirements(repo, index):
    service = ShopService(repo, index)
    first = service.chat("Recommend a laptop under ₹60,000")
    assert first.products and all(p.category == "Laptops" and p.price <= 60000 for p in first.products)

    second = service.chat("Which one has the best battery?", first.session_id)
    hours = [float(p.specs["battery_hours"].split()[0]) for p in second.products]
    assert hours == sorted(hours, reverse=True) and {p.id for p in second.products} == {p.id for p in first.products}

    third = service.chat("Show me a cheaper alternative", first.session_id)
    ceiling = second.products[0].price  # "cheaper" refers to the one just singled out
    assert third.products and all(p.category == "Laptops" and p.price < ceiling for p in third.products)
    assert service.sessions[first.session_id].filters.max_price == 60000


def test_offline_tools(repo, index):
    service = ShopService(repo, index)
    assert service.chat("compare LAP-001 and LAP-002").tools_used == ["product_comparison"]
    assert service.chat("is LAP-001 in stock?").tools_used == ["inventory_check"]
    assert service.chat("reviews of LAP-001").tools_used == ["review_analysis"]
    assert service.chat("what is the warranty on LAP-001?").tools_used == ["rag_qa"]
    assert "couldn't find" in service.chat("price of LAP-999").answer


def test_new_category_drops_old_budget(repo, index):
    service = ShopService(repo, index)
    sid = service.chat("laptop under 30000").session_id
    reply = service.chat("now show me televisions", sid)
    assert all(p.category == "Televisions" for p in reply.products)
    assert service.sessions[sid].filters.max_price is None


def test_sidebar_filters_are_enforced(repo, index):
    reply = ShopService(repo, index).chat("laptop under 90000", ui_filters=SearchFilters(max_price=40000))
    assert reply.products and all(p.price <= 40000 for p in reply.products)


def call(name, args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": "c1"}])


def test_llm_agent_calls_tool_and_remembers(repo, index):
    llm = scripted(call("search_products", {"filters": {"category": "Laptops", "max_price": 60000}}),
                   "Here are some laptops.", "Follow-up answer.")
    service = ShopService(repo, index, llm)
    reply = service.chat("laptop under 60000")
    assert reply.mode == "llm" and reply.tools_used == ["product_search"] and reply.products
    service.chat("and the battery?", reply.session_id)
    seen = " ".join(str(m.content) for m in llm.seen[-1])
    assert "laptop under 60000" in seen and "Here are some laptops." in seen
    assert reply.products[0].code in llm.seen[-1][0].content


def test_llm_invented_price_is_flagged(repo, index):
    reply = ShopService(repo, index, scripted("It costs ₹12,345.")).chat("hello")
    assert any("could not be verified" in n for n in reply.notices)


def test_llm_failure_falls_back(repo, index):
    reply = ShopService(repo, index, broken()).chat("laptop under 60000")
    assert reply.mode == "offline" and reply.products and any("failed" in n for n in reply.notices)


def test_api(repo, index):
    service = ShopService(repo, index)
    app.dependency_overrides[get_service] = lambda: service
    try:
        client = TestClient(app)
        assert client.get("/health").json()["status"] == "ok"
        assert len(client.get("/products", params={"category": "Laptops", "limit": 3}).json()) == 3
        assert client.get("/products/999999").status_code == 404
        assert client.post("/chat", json={"message": ""}).status_code == 422
        assert client.post("/chat", json={"message": "phones under 20000"}).json()["products"]
    finally:
        app.dependency_overrides.clear()


def test_spec_filter_with_spec_sort(repo):
    reply = ShopService(repo).chat("best camera phone with 8GB RAM")
    assert reply.products and "unavailable" not in reply.answer


def test_references_survive_single_lookups(repo, index):
    service = ShopService(repo, index)
    first = service.chat("Recommend a laptop under 60000")
    sid = first.session_id
    second = service.chat("is the second one in stock?", sid)
    third = service.chat("reviews of the third one", sid)
    assert [p.id for p in second.products] == [first.products[1].id]
    assert [p.id for p in third.products] == [first.products[2].id]


def test_missing_attribute_and_unknown_product(repo, index):
    service = ShopService(repo, index)
    assert "not available" in service.chat("does AUD-001 have GPS?").answer
    assert "couldn't find" in service.chat("do you sell sofas?").answer
