// Jedno miejsce na komunikację z Django REST Framework.
const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api";

export class ApiError extends Error {}

function komunikatBledu(body) {
  if (Array.isArray(body)) return body.join(" ");
  if (body && typeof body === "object") return Object.values(body).flat().join(" ");
  return "Nieznany błąd serwera.";
}

async function request(path, options) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, options);
  } catch {
    throw new ApiError("Brak połączenia z serwerem Django (port 8000).");
  }
  const body = await response.json();
  if (!response.ok) throw new ApiError(komunikatBledu(body));
  return body;
}

export const fetchProducts = () => request("/products/");

export const fetchProduct = (slug) => request(`/products/${slug}/`);

// Ten sam idempotencyKey przy ponowieniu (podwójny klik, zerwane połączenie) = to samo zamówienie na serwerze.
export const placeOrder = ({ items, idempotencyKey }) =>
  request("/orders/", {
    method: "POST",
    headers: { "Content-Type": "application/json", "Idempotency-Key": idempotencyKey },
    body: JSON.stringify({ items }),
  });

export const searchAddresses = (query) => request(`/fracht/adresy/?q=${encodeURIComponent(query)}`);

export const createFreightQuote = (order) =>
  request("/fracht/wyceny/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(order),
  });
