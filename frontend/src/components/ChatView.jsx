import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  AlertCircle,
  ArrowUp,
  Bot,
  Info,
  Laptop,
  MessageSquare,
  Plus,
  Scale,
  ShoppingBag,
  Sparkles,
  Trash2,
  User,
  Wrench,
} from "lucide-react";
import ComparisonTable from "./ComparisonTable.jsx";
import ProductCard from "./ProductCard.jsx";
import { formatToolName } from "../utils/format.js";

const SUGGESTED_PROMPTS = [
  {
    icon: Laptop,
    title: "Laptop recommendations",
    prompt: "Recommend a laptop under ₹60,000",
  },
  {
    icon: Scale,
    title: "Compare two products",
    prompt: "Compare LAP-001 and LAP-002",
  },
  {
    icon: Sparkles,
    title: "Reviews & feedback",
    prompt: "What do people say about CAM-004?",
  },
  {
    icon: ShoppingBag,
    title: "Stock & features",
    prompt: "Does AUD-005 have noise cancelling and is it in stock?",
  },
];

export default function ChatView({
  conversations,
  activeConversationId,
  onNewChat,
  onSelectConversation,
  onDeleteConversation,
  messages,
  loading,
  draft,
  onDraftChange,
  onSend,
  apiOffline,
  activeFilterCount,
  selectedCodes,
  wishlistCodes,
  compareMax,
  onToggleWishlist,
  onToggleCompare,
  onOpenDetails,
}) {
  const endRef = useRef(null);
  const [focused, setFocused] = useState(false);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, loading]);

  function handleSubmit(e) {
    e.preventDefault();
    const trimmed = draft.trim();
    if (!trimmed || loading) return;
    onSend(trimmed);
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  }

  const compareDisabled = selectedCodes.size >= compareMax;

  return (
    <div className="assistant-shell">
      <aside className="history-rail" aria-label="Chat history">
        <button type="button" className="btn btn--primary btn--full" onClick={onNewChat}>
          <Plus size={16} strokeWidth={2.2} />
          New chat
        </button>

        <div className="history-rail__section">
          <h2 className="filter-heading">Recent chats</h2>
          {conversations.length === 0 ? (
            <p className="muted-sm">Your conversations appear here.</p>
          ) : (
            <ul className="history-list">
              {conversations.map((conv) => {
                const isActive = conv.id === activeConversationId;
                return (
                  <li key={conv.id} className="history-item">
                    <button
                      type="button"
                      className={`history-btn ${isActive ? "history-btn--active" : ""}`}
                      onClick={() => onSelectConversation(conv.id)}
                      title={conv.title}
                    >
                      <MessageSquare size={14} className="history-btn__icon" />
                      <span className="history-btn__text">{conv.title}</span>
                    </button>
                    <button
                      type="button"
                      className="history-del"
                      onClick={() => onDeleteConversation(conv.id)}
                      aria-label={`Delete conversation ${conv.title}`}
                    >
                      <Trash2 size={13} />
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        {activeFilterCount > 0 && (
          <div className="filter-active-note">
            <Sparkles size={13} />
            <span>
              {activeFilterCount} Explore filter{activeFilterCount === 1 ? "" : "s"} active
            </span>
          </div>
        )}
      </aside>

      <div className="chat-pane">
        <div className="chat-scroll">
          <div className="chat-inner">
            {messages.length === 0 ? (
              <section className="welcome">
                <span className="ai-badge ai-badge--static">
                  <span className="ai-badge__spark" aria-hidden="true">✦</span>
                  Hybrid search · RAG · Fact-checked prices
                </span>
                <h1 className="welcome__title">How can I help you shop today?</h1>
                <p className="welcome__subtitle">
                  Ask for recommendations, compare specs side by side, check stock, or summarize
                  customer reviews. Filters set in Explore carry over automatically.
                </p>

                <div className="prompt-grid">
                  {SUGGESTED_PROMPTS.map(({ icon: Icon, title, prompt }) => (
                    <button
                      key={prompt}
                      type="button"
                      className="prompt-card"
                      disabled={loading}
                      onClick={() => onSend(prompt)}
                    >
                      <span className="prompt-card__icon">
                        <Icon size={17} />
                      </span>
                      <span className="prompt-card__title">{title}</span>
                      <span className="prompt-card__text">{prompt}</span>
                    </button>
                  ))}
                </div>
              </section>
            ) : (
              <div className="message-list" role="log" aria-live="polite">
                {messages.map((msg) => {
                  const isUser = msg.role === "user";
                  return (
                    <div
                      key={msg.id}
                      className={`message ${isUser ? "message--user" : "message--assistant"}`}
                    >
                      <div className="message__avatar" aria-hidden="true">
                        {isUser ? <User size={15} /> : <Bot size={16} />}
                      </div>

                      <div className="message__body">
                        <div
                          className={`message__bubble ${
                            isUser ? "message__bubble--user" : "message__bubble--assistant"
                          } ${msg.isError ? "message__bubble--error" : ""}`}
                        >
                          {msg.isError && <AlertCircle size={15} className="inline-icon" />}
                          {isUser ? (
                            <p>{msg.content}</p>
                          ) : (
                            <div className="markdown">
                              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                {msg.content}
                              </ReactMarkdown>
                            </div>
                          )}
                        </div>

                        {!isUser && (msg.tools_used?.length > 0 || msg.mode) && (
                          <div className="message__meta">
                            {msg.mode && (
                              <span className="meta-tag">
                                {msg.mode === "llm" ? "AI" : "Rule-based"}
                              </span>
                            )}
                            {msg.tools_used?.map((tool, i) => (
                              <span key={`${tool}-${i}`} className="meta-tag meta-tag--tool">
                                <Wrench size={10} />
                                {formatToolName(tool)}
                              </span>
                            ))}
                          </div>
                        )}

                        {!isUser && msg.notices?.length > 0 && (
                          <div className="notice-stack">
                            {msg.notices.map((notice, i) => (
                              <div key={i} className="notice">
                                <Info size={13} />
                                <span>{notice}</span>
                              </div>
                            ))}
                          </div>
                        )}

                        {!isUser && msg.comparison?.length > 0 && (
                          <ComparisonTable rows={msg.comparison} />
                        )}

                        {!isUser && msg.products?.length > 0 && (
                          <div className="product-grid product-grid--3">
                            {msg.products.map((product) => (
                              <ProductCard
                                key={`${msg.id}-${product.id}`}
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
                      </div>
                    </div>
                  );
                })}

                {loading && (
                  <div className="message message--assistant">
                    <div className="message__avatar" aria-hidden="true">
                      <Bot size={16} />
                    </div>
                    <div className="message__body">
                      <div className="message__bubble message__bubble--assistant typing">
                        <span className="typing__dot" />
                        <span className="typing__dot" />
                        <span className="typing__dot" />
                        <span className="typing__label">Searching the catalog…</span>
                      </div>
                    </div>
                  </div>
                )}

                <div ref={endRef} />
              </div>
            )}
          </div>
        </div>

        <div className="composer-wrap">
          <form
            className={`composer ${focused ? "composer--focused" : ""}`}
            onSubmit={handleSubmit}
          >
            <textarea
              rows={1}
              maxLength={1000}
              className="composer__input"
              placeholder="Ask anything — e.g. Recommend a laptop under ₹60,000"
              value={draft}
              onChange={(e) => onDraftChange(e.target.value)}
              onKeyDown={handleKeyDown}
              onFocus={() => setFocused(true)}
              onBlur={() => setFocused(false)}
              disabled={loading}
              aria-label="Message ShopMate AI"
            />
            <div className="composer__footer">
              <span className="composer__hint">
                {apiOffline
                  ? "API offline — start backend on port 8000"
                  : "Enter to send · Shift+Enter for new line"}
              </span>
              <div className="composer__right">
                <span className="composer__count">{draft.length}/1000</span>
                <button
                  type="submit"
                  className="send-btn"
                  disabled={!draft.trim() || loading}
                  aria-label="Send message"
                >
                  <ArrowUp size={17} strokeWidth={2.4} />
                </button>
              </div>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
