export function formatINR(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "—";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(Number(value));
}

export function getDiscountPercent(price, mrp) {
  if (!mrp || !price || mrp <= price) return 0;
  return Math.round((1 - price / mrp) * 100);
}

export function formatSpecKey(key) {
  return String(key)
    .replace(/_/g, " ")
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

export function formatToolName(tool) {
  return String(tool).replace(/_/g, " ");
}

export function getSpecSummary(specs, maxItems = 3) {
  if (!specs || typeof specs !== "object") return "";
  return Object.values(specs)
    .filter((v) => v !== null && v !== undefined && String(v).trim() !== "")
    .slice(0, maxItems)
    .map((v) => String(v))
    .join(" · ");
}

export function getProductBadge(product) {
  if (!product) return null;
  const discount = getDiscountPercent(product.price, product.mrp);
  if (product.rating >= 4.7 && product.review_count >= 100) return "AI Top Pick";
  if (discount >= 20 && product.rating >= 4.2) return "Best Value";
  if (product.rating >= 4.5) return "Top Rated";
  return null;
}

export function createEmptyFilters() {
  return {
    category: null,
    brands: [],
    min_price: "",
    max_price: "",
    min_rating: 0,
    in_stock: false,
  };
}

export function countActiveFilters(filters) {
  let count = 0;
  if (filters.category) count += 1;
  if (filters.brands?.length) count += filters.brands.length;
  if (filters.min_price !== "" && filters.min_price !== null) count += 1;
  if (filters.max_price !== "" && filters.max_price !== null) count += 1;
  if (Number(filters.min_rating) > 0) count += 1;
  if (filters.in_stock) count += 1;
  return count;
}

export function makeId() {
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}
