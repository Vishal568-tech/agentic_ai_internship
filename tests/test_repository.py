from src.models.schemas import SearchFilters, SpecFilter


def test_filters_combine(repo):
    f = SearchFilters(category="Laptops", max_price=60000, min_rating=4, in_stock=True,
                      specs=[SpecFilter(key="ram_gb", op=">=", value=16)])
    results = repo.search(f, limit=20)
    assert results
    for p in results:
        assert p.category == "Laptops" and p.price <= 60000 and p.rating >= 4 and p.available_qty > 0
        assert int(p.specs["ram_gb"].split()[0]) >= 16
    assert repo.count(f) >= len(results)


def test_sorting(repo):
    f = SearchFilters(category="Smartphones")
    prices = [p.price for p in repo.search(f, sort="price_asc", limit=10)]
    assert prices == sorted(prices)
    battery = [float(p.specs["battery_mah"].split()[0])
               for p in repo.search(f, limit=10, sort_spec=("battery_mah", True))]
    assert battery == sorted(battery, reverse=True)
    assert len(repo.search(f, sort="value", limit=5)) == 5


def test_codes_and_order(repo):
    ids = repo.ids_for_codes(["LAP-001", "LAP-002", "LAP-999"])
    assert set(ids) == {"LAP-001", "LAP-002"}
    products = repo.get([ids["LAP-002"], ids["LAP-001"]])
    assert [p.code for p in products] == ["LAP-002", "LAP-001"]


def test_stock_matches_warehouses(repo):
    for p in repo.search(SearchFilters(), limit=10):
        assert sum(repo.stock_by_warehouse(p.id).values()) == p.available_qty


def test_injection_is_just_a_value(repo):
    assert repo.search(SearchFilters(category="x' OR '1'='1")) == []
