const API_BASE_URL = import.meta.env.VITE_API_URL || "";

async function request(path, options) {
  const response = await fetch(`${API_BASE_URL}/api${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...options?.headers },
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(body.detail)
      ? body.detail.map((item) => item.msg).join("; ")
      : body.detail;
    throw new Error(detail || "Something went wrong. Please try again.");
  }
  return body;
}

export async function fetchStoreData() {
  const [catalog, orders, payments, inventory] = await Promise.all([
    request("/catalog"),
    request("/orders"),
    request("/payments"),
    request("/inventory"),
  ]);
  return { products: catalog.products, orders: orders.orders, payments: payments.payments, inventory };
}

export function placeOrder(payload) {
  return request("/orders", { method: "POST", body: JSON.stringify(payload) });
}
