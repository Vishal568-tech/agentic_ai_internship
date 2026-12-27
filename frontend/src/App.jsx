import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";
import { fetchHealth, fetchMeta, sendChatMessage } from "./api.js";
import CatalogView from "./components/CatalogView.jsx";
import ChatView from "./components/ChatView.jsx";
import CompareBar from "./components/CompareBar.jsx";
import ProductModal from "./components/ProductModal.jsx";
import TopBar from "./components/TopBar.jsx";
import { countActiveFilters, createEmptyFilters, makeId } from "./utils/format.js";

const COMPARE_MAX = 4;
const STORAGE_CONVS = "shopmate_conversations_v1";
const STORAGE_THEME = "shopmate_theme_v1";
const STORAGE_WISHLIST = "shopmate_wishlist_v1";

function loadJSON(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function loadTheme() {
  try {
    const saved = localStorage.getItem(STORAGE_THEME);
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    // ignore
  }
  return "light";
}

export default function App() {
  const [theme, setTheme] = useState(loadTheme);
  const [view, setView] = useState("catalog");

  const [health, setHealth] = useState(null);
  const [meta, setMeta] = useState({ categories: [], brands: [] });
  const [apiError, setApiError] = useState(null);

  const [searchQuery, setSearchQuery] = useState("");
  const [filters, setFilters] = useState(createEmptyFilters);
  const [conversations, setConversations] = useState(() => {
    const data = loadJSON(STORAGE_CONVS, []);
    return Array.isArray(data) ? data : [];
  });
  const [activeConvId, setActiveConvId] = useState(null);
  const [draft, setDraft] = useState("");
  const [chatLoading, setChatLoading] = useState(false);

  const [wishlistCodes, setWishlistCodes] = useState(() => {
    const data = loadJSON(STORAGE_WISHLIST, []);
    return new Set(Array.isArray(data) ? data : []);
  });
  const [compareMap, setCompareMap] = useState(() => new Map());
  const [modalProduct, setModalProduct] = useState(null);

  const loadBackendInfo = useCallback(async () => {
    setApiError(null);
    try {
      const [metaRes, healthRes] = await Promise.all([
        fetchMeta(),
        fetchHealth().catch(() => ({ status: "ok", llm: false, vector_search: false })),
      ]);
      setMeta({
        categories: Array.isArray(metaRes?.categories) ? metaRes.categories : [],
        brands: Array.isArray(metaRes?.brands) ? metaRes.brands : [],
      });
      setHealth(healthRes);
    } catch (err) {
      setApiError(err.message || "The ShopMate API is not reachable.");
      setHealth(null);
    }
  }, []);

  useEffect(() => {
    loadBackendInfo();
  }, [loadBackendInfo]);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem(STORAGE_THEME, theme);
    } catch {
      // ignore
    }
  }, [theme]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_CONVS, JSON.stringify(conversations.slice(0, 30)));
    } catch {
      // ignore
    }
  }, [conversations]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_WISHLIST, JSON.stringify(Array.from(wishlistCodes)));
    } catch {
      // ignore
    }
  }, [wishlistCodes]);

  const activeConversation = useMemo(
    () => conversations.find((c) => c.id === activeConvId) || null,
    [conversations, activeConvId]
  );

  const messages = activeConversation?.messages || [];
  const selectedProducts = useMemo(() => Array.from(compareMap.values()), [compareMap]);
  const selectedCodes = useMemo(() => new Set(compareMap.keys()), [compareMap]);
  const activeFilterCount = useMemo(() => countActiveFilters(filters), [filters]);

  function handleToggleWishlist(code) {
    setWishlistCodes((prev) => {
      const next = new Set(prev);
      if (next.has(code)) next.delete(code);
      else next.add(code);
      return next;
    });
  }

  function handleToggleCompare(product) {
    setCompareMap((prev) => {
      const next = new Map(prev);
      if (next.has(product.code)) next.delete(product.code);
      else if (next.size < COMPARE_MAX) next.set(product.code, product);
      return next;
    });
  }

  function handleRemoveCompare(code) {
    setCompareMap((prev) => {
      const next = new Map(prev);
      next.delete(code);
      return next;
    });
  }

  function handleClearCompare() {
    setCompareMap(new Map());
  }

  function handleNewChat() {
    setActiveConvId(null);
    setDraft("");
    setView("chat");
  }

  function handleSelectConversation(id) {
    setActiveConvId(id);
    setView("chat");
  }

  function handleDeleteConversation(id) {
    setConversations((prev) => prev.filter((c) => c.id !== id));
    if (activeConvId === id) setActiveConvId(null);
  }

  function handleSearchSubmit() {
    setView("catalog");
  }

  async function handleSend(text) {
    const prompt = text.trim();
    if (!prompt || chatLoading) return;

    const convId = activeConvId || makeId();
    const existingConv = conversations.find((c) => c.id === convId);
    const sessionId = existingConv?.sessionId || null;

    const userMessage = { id: makeId(), role: "user", content: prompt };

    setView("chat");
    setDraft("");
    setActiveConvId(convId);
    setChatLoading(true);

    setConversations((prev) => {
      const found = prev.find((c) => c.id === convId);
      if (found) {
        return prev.map((c) =>
          c.id === convId ? { ...c, messages: [...c.messages, userMessage] } : c
        );
      }
      const title = prompt.length > 40 ? `${prompt.slice(0, 40)}…` : prompt;
      return [{ id: convId, sessionId: null, title, messages: [userMessage] }, ...prev];
    });

    try {
      const reply = await sendChatMessage({ message: prompt, sessionId, filters });
      const assistantMessage = {
        id: makeId(),
        role: "assistant",
        content: reply.answer,
        products: reply.products || [],
        comparison: reply.comparison || [],
        tools_used: reply.tools_used || [],
        mode: reply.mode,
        notices: reply.notices || [],
      };

      setConversations((prev) =>
        prev.map((c) =>
          c.id === convId
            ? {
                ...c,
                sessionId: reply.session_id,
                messages: [...c.messages, assistantMessage],
              }
            : c
        )
      );
      if (apiError) loadBackendInfo();
    } catch (err) {
      const errorMessage = {
        id: makeId(),
        role: "assistant",
        isError: true,
        content:
          err.message && err.status
            ? `Server error: ${err.message}`
            : "I couldn't reach the ShopMate API. Make sure the backend is running on port 8000.",
      };
      setConversations((prev) =>
        prev.map((c) =>
          c.id === convId ? { ...c, messages: [...c.messages, errorMessage] } : c
        )
      );
    } finally {
      setChatLoading(false);
    }
  }

  function handleRunComparison() {
    if (selectedProducts.length < 2) return;
    const codes = selectedProducts.map((p) => p.code);
    handleClearCompare();
    handleSend(`Compare ${codes.join(" and ")}`);
  }

  function handleOpenCompare() {
    if (selectedProducts.length >= 2) {
      handleRunComparison();
    } else {
      setView("catalog");
    }
  }

  function handleAskAboutProduct(product) {
    setModalProduct(null);
    setView("chat");
    setDraft(`Tell me about ${product.name} (${product.code}) and its reviews`);
  }

  return (
    <div className={`app-shell ${selectedProducts.length > 0 ? "app-shell--has-compare" : ""}`}>
      <TopBar
        view={view}
        onViewChange={setView}
        searchQuery={searchQuery}
        onSearchChange={(q) => {
          setSearchQuery(q);
          if (view !== "catalog" && q.trim()) setView("catalog");
        }}
        onSearchSubmit={handleSearchSubmit}
        compareCount={selectedProducts.length}
        onOpenCompare={handleOpenCompare}
        health={health}
        apiError={apiError}
        onRetryConnection={loadBackendInfo}
        theme={theme}
        onToggleTheme={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
      />

      {apiError && (
        <div className="api-banner" role="alert">
          <div className="api-banner__text">
            <AlertTriangle size={15} />
            <span>
              ShopMate API is unreachable. Start MySQL and run{" "}
              <code>uvicorn src.api:app --port 8000</code>, then retry.
            </span>
          </div>
          <button type="button" className="btn btn--secondary btn--sm" onClick={loadBackendInfo}>
            <RefreshCw size={13} />
            Retry
          </button>
        </div>
      )}

      <main className="main-area">
        {view === "catalog" ? (
          <CatalogView
            meta={meta}
            filters={filters}
            onFiltersChange={setFilters}
            onResetFilters={() => setFilters(createEmptyFilters())}
            searchQuery={searchQuery}
            selectedCodes={selectedCodes}
            wishlistCodes={wishlistCodes}
            compareMax={COMPARE_MAX}
            onToggleWishlist={handleToggleWishlist}
            onToggleCompare={handleToggleCompare}
            onOpenDetails={setModalProduct}
            onAskAI={() => setView("chat")}
          />
        ) : (
          <ChatView
            conversations={conversations}
            activeConversationId={activeConvId}
            onNewChat={handleNewChat}
            onSelectConversation={handleSelectConversation}
            onDeleteConversation={handleDeleteConversation}
            messages={messages}
            loading={chatLoading}
            draft={draft}
            onDraftChange={setDraft}
            onSend={handleSend}
            apiOffline={Boolean(apiError)}
            activeFilterCount={activeFilterCount}
            selectedCodes={selectedCodes}
            wishlistCodes={wishlistCodes}
            compareMax={COMPARE_MAX}
            onToggleWishlist={handleToggleWishlist}
            onToggleCompare={handleToggleCompare}
            onOpenDetails={setModalProduct}
          />
        )}
      </main>

      <CompareBar
        selectedProducts={selectedProducts}
        maxCompare={COMPARE_MAX}
        onRemove={handleRemoveCompare}
        onClear={handleClearCompare}
        onCompare={handleRunComparison}
      />

      <ProductModal
        product={modalProduct}
        isSelected={modalProduct ? selectedCodes.has(modalProduct.code) : false}
        compareDisabled={selectedCodes.size >= COMPARE_MAX}
        onToggleCompare={handleToggleCompare}
        onAskAI={handleAskAboutProduct}
        onClose={() => setModalProduct(null)}
      />
    </div>
  );
}
