import { ArrowLeftRight, X } from "lucide-react";

export default function CompareBar({ selectedProducts, maxCompare, onRemove, onClear, onCompare }) {
  if (selectedProducts.length === 0) return null;

  const canCompare = selectedProducts.length >= 2;

  return (
    <div className="compare-bar" role="region" aria-label="Selected products for comparison">
      <div className="compare-bar__inner">
        <div className="compare-bar__chips">
          <span className="compare-bar__label">
            Compare ({selectedProducts.length}/{maxCompare})
          </span>
          {selectedProducts.map((p) => (
            <span key={p.code} className="compare-chip">
              <span className="compare-chip__code">{p.code}</span>
              <span className="compare-chip__name">{p.name}</span>
              <button
                type="button"
                className="compare-chip__remove"
                onClick={() => onRemove(p.code)}
                aria-label={`Remove ${p.name} from comparison`}
              >
                <X size={12} />
              </button>
            </span>
          ))}
        </div>

        <div className="compare-bar__actions">
          <button type="button" className="btn btn--ghost btn--sm" onClick={onClear}>
            Clear
          </button>
          <button
            type="button"
            className="btn btn--primary btn--sm"
            disabled={!canCompare}
            onClick={onCompare}
          >
            <ArrowLeftRight size={14} />
            <span>{canCompare ? `Compare ${selectedProducts.length}` : "Pick 1 more"}</span>
          </button>
        </div>
      </div>
    </div>
  );
}
