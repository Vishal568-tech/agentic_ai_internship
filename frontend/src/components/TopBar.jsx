import { Bot, Moon, RefreshCw, Scale, Search, Sparkles, Sun, WifiOff, X } from "lucide-react";

export default function TopBar({
  view,
  onViewChange,
  searchQuery,
  onSearchChange,
  onSearchSubmit,
  compareCount,
  onOpenCompare,
  health,
  apiError,
  onRetryConnection,
  theme,
  onToggleTheme,
}) {
  const isOnline = Boolean(health) && !apiError;

  function handleSubmit(e) {
    e.preventDefault();
    onSearchSubmit();
  }

  return (
    <header className="topbar">
      <div className="topbar__inner">
        <div className="topbar__left">
          <button
            type="button"
            className="brand-btn"
            onClick={() => onViewChange("catalog")}
            aria-label="ShopMate AI Home"
          >
            <span className="brand-mark" aria-hidden="true">
              <Sparkles size={18} strokeWidth={2.2} />
            </span>
            <span className="brand-name">ShopMate AI</span>
          </button>

          <nav className="topnav" aria-label="Primary">
            <button
              type="button"
              className={`topnav__link ${view === "catalog" ? "topnav__link--active" : ""}`}
              onClick={() => onViewChange("catalog")}
            >
              Explore
            </button>
            <button
              type="button"
              className={`topnav__link ${view === "chat" ? "topnav__link--active" : ""}`}
              onClick={() => onViewChange("chat")}
            >
              <Bot size={16} className="topnav__icon" aria-hidden="true" />
              <span>AI Assistant</span>
            </button>
          </nav>
        </div>

        <form className="topbar__search" onSubmit={handleSubmit} role="search">
          <Search size={16} className="topbar__search-icon" aria-hidden="true" />
          <input
            type="search"
            className="topbar__search-input"
            placeholder="What are you looking for today?"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            aria-label="Search products"
          />
          {searchQuery && (
            <button
              type="button"
              className="topbar__search-clear"
              onClick={() => onSearchChange("")}
              aria-label="Clear search"
            >
              <X size={14} />
            </button>
          )}
        </form>

        <div className="topbar__right">
          {isOnline ? (
            <span
              className={`status-pill ${health.llm ? "status-pill--llm" : "status-pill--rule"}`}
              title={`API online · Vector search: ${health.vector_search ? "enabled" : "disabled"}`}
            >
              <span className="status-dot" />
              <span className="status-label">{health.llm ? "AI" : "Rule-based"}</span>
            </span>
          ) : (
            <button
              type="button"
              className="status-pill status-pill--error"
              onClick={onRetryConnection}
              title="Retry API connection"
            >
              <WifiOff size={12} />
              <span className="status-label">Offline</span>
              <RefreshCw size={11} />
            </button>
          )}

          <button
            type="button"
            className="circle-btn"
            onClick={onToggleTheme}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          >
            {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
          </button>

          <button
            type="button"
            className={`circle-btn ${compareCount > 0 ? "circle-btn--active" : ""}`}
            onClick={onOpenCompare}
            aria-label={`Compare ${compareCount} products`}
            title={
              compareCount >= 2
                ? `Compare ${compareCount} selected products`
                : "Select 2–4 products to compare"
            }
          >
            <Scale size={18} />
            {compareCount > 0 && <span className="circle-badge">{compareCount}</span>}
          </button>
        </div>
      </div>
    </header>
  );
}
