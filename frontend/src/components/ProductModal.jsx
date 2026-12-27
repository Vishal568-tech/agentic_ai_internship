import { useEffect, useState } from "react";
import { Check, MessageSquare, Package, Star, X } from "lucide-react";
import { formatINR, formatSpecKey, getDiscountPercent } from "../utils/format.js";

export default function ProductModal({
  product,
  isSelected,
  compareDisabled,
  onToggleCompare,
  onAskAI,
  onClose,
}) {
  const [imgFailed, setImgFailed] = useState(false);

  useEffect(() => {
    setImgFailed(false);
  }, [product?.id]);

  useEffect(() => {
    if (!product) return;
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [product, onClose]);

  if (!product) return null;

  const discount = getDiscountPercent(product.price, product.mrp);
  const inStock = product.available_qty > 0;
  const specs = Object.entries(product.specs || {});

  return (
    <div className="modal-backdrop" onClick={onClose} role="presentation">
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="product-modal-title"
        onClick={(e) => e.stopPropagation()}
      >
        <button type="button" className="icon-btn modal__close" onClick={onClose} aria-label="Close details">
          <X size={18} />
        </button>

        <div className="modal__grid">
          <div className="modal__media">
            {product.image_url && !imgFailed ? (
              <img src={product.image_url} alt={product.name} onError={() => setImgFailed(true)} />
            ) : (
              <div className="product-card__fallback product-card__fallback--lg">
                <Package size={44} strokeWidth={1.5} />
                <span>{product.category}</span>
              </div>
            )}
            {discount > 0 && <span className="ai-badge discount-pill">{discount}% OFF</span>}
          </div>

          <div className="modal__info">
            <div className="modal__eyebrow">
              <span className="badge">{product.category}</span>
              <span className="badge badge--mono">{product.code}</span>
              <span className={`stock-pill ${inStock ? "stock-pill--in" : "stock-pill--out"}`}>
                {inStock ? `${product.available_qty} in stock` : "Out of stock"}
              </span>
            </div>

            <h2 id="product-modal-title" className="modal__title">
              {product.name}
            </h2>
            <p className="modal__brand">by {product.brand}</p>

            <div className="rating-inline modal__rating">
              {product.rating ? (
                <>
                  <Star size={15} className="star-icon" fill="currentColor" />
                  <strong>{Number(product.rating).toFixed(1)}</strong>
                  <span className="muted-sm">({product.review_count} customer reviews)</span>
                </>
              ) : (
                <span className="muted-sm">No customer reviews yet</span>
              )}
            </div>

            <div className="modal__price-row">
              <span className="modal__price">{formatINR(product.price)}</span>
              {discount > 0 && (
                <>
                  <span className="modal__mrp">{formatINR(product.mrp)}</span>
                  <span className="badge badge--success">Save {formatINR(product.mrp - product.price)}</span>
                </>
              )}
            </div>

            {product.description && <p className="modal__desc">{product.description}</p>}

            <div className="modal__actions">
              <button
                type="button"
                className="btn btn--primary"
                onClick={() => onAskAI(product)}
              >
                <MessageSquare size={15} />
                Ask AI about this
              </button>
              <button
                type="button"
                className={`btn ${isSelected ? "btn--active-outline" : "btn--secondary"}`}
                onClick={() => onToggleCompare(product)}
                disabled={compareDisabled && !isSelected}
              >
                {isSelected && <Check size={15} />}
                {isSelected ? "Added to compare" : "Add to compare"}
              </button>
            </div>
          </div>
        </div>

        {specs.length > 0 && (
          <div className="modal__specs">
            <h3 className="modal__specs-title">Specifications</h3>
            <div className="specs-grid">
              {specs.map(([key, value]) => (
                <div key={key} className="specs-grid__item">
                  <span className="specs-grid__key">{formatSpecKey(key)}</span>
                  <span className="specs-grid__val">{String(value)}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
