import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, fetchProducts, placeOrder } from "./api";

function odpowiedz(status, body) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

afterEach(() => vi.unstubAllGlobals());

describe("api", () => {
  it("pobiera listę produktów", async () => {
    vi.stubGlobal("fetch", vi.fn(() => odpowiedz(200, [{ id: 1 }])));

    await expect(fetchProducts()).resolves.toEqual([{ id: 1 }]);
  });

  it("wysyła zamówienie z kluczem idempotencji", async () => {
    const fetchMock = vi.fn(() => odpowiedz(201, { id: 7 }));
    vi.stubGlobal("fetch", fetchMock);

    const zamowienie = await placeOrder({ items: [{ product_id: 1, quantity: 2 }], idempotencyKey: "klucz-1" });

    expect(zamowienie).toEqual({ id: 7 });
    expect(fetchMock.mock.calls[0][1].headers["Idempotency-Key"]).toBe("klucz-1");
  });

  it("zamienia błąd 400 na czytelny komunikat", async () => {
    vi.stubGlobal("fetch", vi.fn(() => odpowiedz(400, ["Brak wystarczającej ilości produktu: Kawa (dostępne: 1)."])));

    await expect(placeOrder({ items: [], idempotencyKey: "k" })).rejects.toThrow(
      new ApiError("Brak wystarczającej ilości produktu: Kawa (dostępne: 1).")
    );
  });
});
