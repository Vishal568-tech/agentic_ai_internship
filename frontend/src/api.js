const BASE_URL = (import.meta.env.VITE_API_URL || "/api").replace(/\/+$/, "");

async function request(path, options = {}) {
  const response = await fetch(`${BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    } catch {
      // ignore JSON parse errors
    }
    const err = new Error(detail);
    err.status = response.status;
    throw err;
  }

  return response.json();
}

export function fetchHealth() {
  return request("/health");
}

export function fetchMeta() {
  return request("/meta");
}

export function fetchProducts({ q = "", sort = "relevance", limit = 24, filters = {} } = {}) {
  const params = new URLSearchParams();
  if (q.trim()) params.set("q", q.trim());
  if (sort) params.set("sort", sort);
  if (limit) params.set("limit", String(limit));
  if (filters.category) params.set("category", filters.category);
  if (Array.isArray(filters.brands)) {
    filters.brands.forEach((b) => params.append("brand", b));
  }
  if (filters.min_price !== null && filters.min_price !== "" && filters.min_price !== undefined) {
    params.set("min_price", String(filters.min_price));
  }
  if (filters.max_price !== null && filters.max_price !== "" && filters.max_price !== undefined) {
    params.set("max_price", String(filters.max_price));
  }
  if (filters.min_rating !== null && filters.min_rating !== undefined && Number(filters.min_rating) > 0) {
    params.set("min_rating", String(filters.min_rating));
  }
  if (filters.in_stock) params.set("in_stock", "true");

  const qs = params.toString();
  return request(`/products${qs ? `?${qs}` : ""}`);
}

export function fetchProduct(productId) {
  return request(`/products/${productId}`);
}

export function sendChatMessage({ message, sessionId, filters }) {
  const payload = {
    message,
    session_id: sessionId || null,
    filters: {
      category: filters?.category || null,
      brands: filters?.brands || [],
      min_price:
        filters?.min_price !== null && filters?.min_price !== "" && filters?.min_price !== undefined
          ? Number(filters.min_price)
          : null,
      max_price:
        filters?.max_price !== null && filters?.max_price !== "" && filters?.max_price !== undefined
          ? Number(filters.max_price)
          : null,
      min_rating:
        filters?.min_rating !== null && filters?.min_rating !== undefined && Number(filters.min_rating) > 0
          ? Number(filters.min_rating)
          : null,
      in_stock: Boolean(filters?.in_stock),
    },
  };

  return request("/chat", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
