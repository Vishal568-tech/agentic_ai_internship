import { useEffect, useState } from "react";
import { AlertCircle, PackageSearch, RefreshCw, RotateCcw, Sparkles } from "lucide-react";
import { fetchProducts } from "../api.js";
import { countActiveFilters } from "../utils/format.js";
import ProductCard from "./ProductCard.jsx";

const SORT_OPTIONS = [
  { value: "rating", label: "Highest Rating" },
  { value: "relevance", label: "Relevance" },
  { value: "price_asc", label: "Price: Low to High" },
  { value: "price_desc", label: "Price: High to Low" },
  { value: "value", label: "Best Value" },
];

const BUDGET_PRESETS = [
  { label: "All Prices", min: "", max: "" },
  { label: "Under ₹25,000", min: "", max: "25000" },
  { label: "Under ₹60,000", min: "", max: "60000" },
];

export default function CatalogView({
  meta,
  filters,
  onFiltersChange,
  onResetFilters,
  searchQuery,
  selectedCodes,
  wishlistCodes,
  compareMax,
  onToggleWishlist,
  onToggleCompare,
  onOpenDetails,
  onAskAI,
}) {
  const [debouncedQuery, setDebouncedQuery] = useState(searchQuery);
  const [sort, setSort] = useState("rating");
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedQuery(searchQuery), 260);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);

    fetchProducts({ q: debouncedQuery, sort, limit: 30, filters })
      .then((data) => {
        if (active) setProducts(Array.isArray(data) ? data : []);
      })
      .catch((err) => {
        if (active) setError(err.message || "Could not load products.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [debouncedQuery, sort, filters, reloadKey]);

  const compareDisabled = selectedCodes.size >= compareMax;
  const activeCount = countActiveFilters(filters);
  const categories = meta?.categories || [];
  const brands = meta?.brands || [];

  const invalidPriceRange =
    filters.min_price !== "" &&
    filters.max_price !== "" &&
    Number(filters.min_price) > Number(filters.max_price);

  function toggleBrand(brand) {
    const exists = filters.brands.includes(brand);
    const next = exists
      ? filters.brands.filter((b) => b !== brand)
      : [...filters.brands, brand];
    onFiltersChange({ ...filters, brands: next });
  }

  return (
    <div className="page-scroll">
      <div className="explore-container">
        <div className="explore-header">
          <div>
            <h1 className="page-title">Explore Products</h1>
            <p className="page-subtitle">
              {loading
                ? "Loading catalog…"
                : error
                ? "Connect the ShopMate API to browse products"
                : `Showing ${products.length} item${products.length === 1 ? "" : "s"}${
                    filters.category ? ` in ${filters.category}` : ""
                  }${debouncedQuery ? ` for “${debouncedQuery}”` : ""}`}
            </p>
          </div>

          <div className="sort-wrap">
            <label htmlFor="sort-select" className="sort-label">
              Sort by
            </label>
            <select
              id="sort-select"
              className="select select--sort"
              value={sort}
              onChange={(e) => setSort(e.target.value)}
            >
              {SORT_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="explore-grid">
          <aside className="filter-card" aria-label="Product filters">
            <div className="filter-group">
              <div className="filter-group__head">
                <h2 className="filter-heading">Categories</h2>
                {activeCount > 0 && (
                  <button type="button" className="link-btn" onClick={onResetFilters}>
                    <RotateCcw size={12} />
                    Reset
                  </button>
                )}
              </div>

              <div className="category-list" role="radiogroup" aria-label="Categories">
                <label className="check-row">
                  <input
                    type="radio"
                    name="category"
                    checked={!filters.category}
                    onChange={() => onFiltersChange({ ...filters, category: null })}
                  />
                  <span className={!filters.category ? "check-row__active" : ""}>
                    All Categories
                  </span>
                </label>

                {categories.map((cat) => {
                  const active = filters.category === cat;
                  return (
                    <label key={cat} className="check-row">
                      <input
                        type="radio"
                        name="category"
                        checked={active}
                        onChange={() => onFiltersChange({ ...filters, category: cat })}
                      />
                      <span className={active ? "check-row__active" : ""}>{cat}</span>
                    </label>
                  );
                })}
              </div>
            </div>

            <div className="filter-group filter-group--divider">
              <h2 className="filter-heading">Budget (₹)</h2>
              <div className="pill-row">
                {BUDGET_PRESETS.map((preset) => {
                  const isActive =
                    String(filters.min_price) === preset.min &&
                    String(filters.max_price) === preset.max;
                  return (
                    <button
                      key={preset.label}
                      type="button"
                      className={`budget-pill ${isActive ? "budget-pill--active" : ""}`}
                      onClick={() =>
                        onFiltersChange({
                          ...filters,
                          min_price: preset.min,
                          max_price: preset.max,
                        })
                      }
                    >
                      {preset.label}
                    </button>
                  );
                })}
              </div>

              <div className="price-inputs">
                <input
                  type="number"
                  min="0"
                  step="1000"
                  className="input input--sm"
                  placeholder="Min ₹"
                  aria-label="Minimum price"
                  value={filters.min_price}
                  onChange={(e) => onFiltersChange({ ...filters, min_price: e.target.value })}
                />
                <span className="price-sep">–</span>
                <input
                  type="number"
                  min="0"
                  step="1000"
                  className="input input--sm"
                  placeholder="Max ₹"
                  aria-label="Maximum price"
                  value={filters.max_price}
                  onChange={(e) => onFiltersChange({ ...filters, max_price: e.target.value })}
                />
              </div>
              {invalidPriceRange && (
                <p className="field__warning" role="alert">
                  Min price is above max price.
                </p>
              )}
            </div>

            {brands.length > 0 && (
              <div className="filter-group filter-group--divider">
                <div className="filter-group__head">
                  <h2 className="filter-heading">Brands</h2>
                  {filters.brands.length > 0 && (
                    <button
                      type="button"
                      className="link-btn link-btn--muted"
                      onClick={() => onFiltersChange({ ...filters, brands: [] })}
                    >
                      Clear
                    </button>
                  )}
                </div>
                <div className="brand-chips">
                  {brands.map((brand) => {
                    const active = filters.brands.includes(brand);
                    return (
                      <button
                        key={brand}
                        type="button"
                        className={`budget-pill ${active ? "budget-pill--active" : ""}`}
                        onClick={() => toggleBrand(brand)}
                        aria-pressed={active}
                      >
                        {brand}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            <div className="filter-group filter-group--divider">
              <div className="filter-group__head">
                <label className="filter-heading" htmlFor="explore-rating">
                  Min Rating
                </label>
                <span className="mono-value">
                  {Number(filters.min_rating) > 0 ? `${filters.min_rating}★+` : "Any"}
                </span>
              </div>
              <input
                id="explore-rating"
                type="range"
                min="0"
                max="5"
                step="0.5"
                className="range"
                value={filters.min_rating}
                onChange={(e) =>
                  onFiltersChange({ ...filters, min_rating: Number(e.target.value) })
                }
              />

              <label className="toggle-row" htmlFor="explore-stock">
                <span>In stock only</span>
                <span className="switch">
                  <input
                    id="explore-stock"
                    type="checkbox"
                    checked={filters.in_stock}
                    onChange={(e) =>
                      onFiltersChange({ ...filters, in_stock: e.target.checked })
                    }
                  />
                  <span className="switch__track" />
                </span>
              </label>
            </div>

            <div className="filter-group filter-group--divider ai-callout">
              <div className="ai-callout__head">
                <Sparkles size={16} className="ai-callout__icon" />
                <span className="filter-heading">Need help deciding?</span>
              </div>
              <p className="ai-callout__text">
                Ask ShopMate AI to narrow down these options based on your exact use case.
              </p>
              <button type="button" className="btn btn--primary btn--full" onClick={onAskAI}>
                Ask AI Assistant
              </button>
            </div>
          </aside>

          <section className="explore-results" aria-label="Products">
            {loading ? (
              <div className="product-grid product-grid--3">
                {Array.from({ length: 6 }).map((_, i) => (
                  <div key={i} className="skeleton-card" aria-hidden="true">
                    <div className="skeleton skeleton--img" />
                    <div className="skeleton skeleton--line" />
                    <div className="skeleton skeleton--line skeleton--short" />
                    <div className="skeleton skeleton--price" />
                  </div>
                ))}
              </div>
            ) : error ? (
              <div className="empty-state">
                <AlertCircle size={34} className="empty-state__icon empty-state__icon--err" />
                <h3>ShopMate API is offline</h3>
                <p>
                  Start the database and FastAPI server, then click retry to load your product
                  catalog.
                </p>
                <button
                  type="button"
                  className="btn btn--primary"
                  onClick={() => setReloadKey((k) => k + 1)}
                >
                  <RefreshCw size={14} />
                  Retry
                </button>
              </div>
            ) : products.length === 0 ? (
              <div className="empty-state">
                <PackageSearch size={36} className="empty-state__icon" />
                <h3>No products matched</h3>
                <p>Try widening your search query or clearing your active filters.</p>
                <button type="button" className="btn btn--secondary" onClick={onResetFilters}>
                  Reset filters
                </button>
              </div>
            ) : (
              <div className="product-grid product-grid--3">
                {products.map((product) => (
                  <ProductCard
                    key={product.id}
                    product={product}
                    isSelected={selectedCodes.has(product.code)}
                    isWishlisted={wishlistCodes.has(product.code)}
                    compareDisabled={compareDisabled}
                    onToggleWishlist={onToggleWishlist}
                    onToggleCompare={onToggleCompare}
                    onOpenDetails={onOpenDetails}
                  />
                ))}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
