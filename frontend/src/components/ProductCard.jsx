import { useState } from "react";
import { Check, Heart, Package, Star } from "lucide-react";
import {
  formatINR,
  getDiscountPercent,
  getProductBadge,
  getSpecSummary,
} from "../utils/format.js";

export default function ProductCard({
  product,
  isSelected,
  isWishlisted,
  onToggleWishlist,
  onToggleCompare,
  onOpenDetails,
  compareDisabled = false,
}) {
  const [imgFailed, setImgFailed] = useState(false);

  const discount = getDiscountPercent(product.price, product.mrp);
  const inStock = product.available_qty > 0;
  const specSummary = getSpecSummary(product.specs, 3);
  const aiBadge = getProductBadge(product);

  return (
    <article className={`product-card ${isSelected ? "product-card--selected" : ""}`}>
      <div className="product-card__top">
        <div className="product-card__media-wrap">
          <div
            className="product-card__media"
            onClick={() => onOpenDetails(product)}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                onOpenDetails(product);
              }
            }}
          >
            {product.image_url && !imgFailed ? (
              <img
                src={product.image_url}
                alt={product.name}
                loading="lazy"
                onError={() => setImgFailed(true)}
              />
            ) : (
              <div className="product-card__fallback" aria-hidden="true">
                <Package size={32} strokeWidth={1.5} />
                <span>{product.category}</span>
              </div>
            )}
          </div>

          {aiBadge && (
            <span className="ai-badge">
              <span className="ai-badge__spark" aria-hidden="true">✦</span>
              <span>{aiBadge}</span>
            </span>
          )}

          <button
            type="button"
            className={`wishlist-btn ${isWishlisted ? "wishlist-btn--active" : ""}`}
            onClick={() => onToggleWishlist(product.code)}
            aria-label={isWishlisted ? "Remove from wishlist" : "Save to wishlist"}
            aria-pressed={isWishlisted}
          >
            <Heart size={16} fill={isWishlisted ? "currentColor" : "none"} />
          </button>
        </div>

        <div className="product-card__info">
          <div className="product-card__meta-row">
            <div className="product-card__badges">
              {discount > 0 ? (
                <span className="discount-pill">{discount}% OFF</span>
              ) : (
                <span className="brand-pill">{product.brand}</span>
              )}
              {!inStock && <span className="stock-pill stock-pill--out">Out of stock</span>}
            </div>

            <span className="rating-inline">
              {product.rating ? (
                <>
                  <Star size={14} className="star-icon" fill="currentColor" />
                  <strong>{Number(product.rating).toFixed(1)}</strong>
                  <span className="rating-count">({product.review_count})</span>
                </>
              ) : (
                <span className="rating-count">No reviews</span>
              )}
            </span>
          </div>

          <h3 className="product-card__title">
            <button
              type="button"
              className="product-card__title-btn"
              onClick={() => onOpenDetails(product)}
            >
              {product.name}
            </button>
          </h3>

          <p className="product-card__subtitle">
            {specSummary || `${product.brand} · ${product.category}`}
          </p>
        </div>
      </div>

      <footer className="product-card__footer">
        <div className="product-card__pricing">
          <span className="product-card__price">{formatINR(product.price)}</span>
          {discount > 0 && <span className="product-card__mrp">{formatINR(product.mrp)}</span>}
        </div>

        <button
          type="button"
          className={`btn btn--sm ${isSelected ? "btn--selected" : "btn--primary"}`}
          onClick={() => onToggleCompare(product)}
          disabled={compareDisabled && !isSelected}
          aria-pressed={isSelected}
          title={
            compareDisabled && !isSelected
              ? "Compare up to 4 products at a time"
              : isSelected
              ? "Remove from comparison"
              : "Add to comparison"
          }
        >
          {isSelected && <Check size={14} strokeWidth={2.6} />}
          <span>{isSelected ? "Comparing" : "Compare"}</span>
        </button>
      </footer>
    </article>
  );
}
