import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, createFreightQuote, fetchProducts, placeOrder, searchAddresses } from "./api";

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

describe("api frachtu", () => {
  it("szuka adresów z zakodowanym zapytaniem", async () => {
    const fetchMock = vi.fn(() => odpowiedz(200, [{ label: "Kraków", lat: 50, lon: 19 }]));
    vi.stubGlobal("fetch", fetchMock);

    const wyniki = await searchAddresses("Kraków Rynek");

    expect(wyniki[0].label).toBe("Kraków");
    expect(fetchMock.mock.calls[0][0]).toContain("/fracht/adresy/?q=Krak%C3%B3w%20Rynek");
  });

  it("wysyła zlecenie wyceny jako JSON", async () => {
    const fetchMock = vi.fn(() => odpowiedz(201, { price_net: "853.61" }));
    vi.stubGlobal("fetch", fetchMock);

    const wycena = await createFreightQuote({ weight_t: "40" });

    expect(wycena.price_net).toBe("853.61");
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ weight_t: "40" });
  });

  it("pokazuje komunikat serwera, gdy trasy nie da się wyznaczyć", async () => {
    vi.stubGlobal("fetch", vi.fn(() => odpowiedz(422, { detail: "Nie udało się wyznaczyć trasy." })));

    await expect(createFreightQuote({})).rejects.toThrow("Nie udało się wyznaczyć trasy.");
  });
});
