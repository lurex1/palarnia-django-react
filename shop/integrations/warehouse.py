"""Klient zewnętrznego API magazynu (fulfillment). Błędy dzielimy na tymczasowe (ponawiamy) i ostateczne."""
import httpx

TIMEOUT = httpx.Timeout(5.0, connect=2.0)
KODY_TYMCZASOWE = {408, 429}


class WarehouseError(Exception):
    """Wspólna klasa błędów integracji z magazynem."""


class WarehouseTemporaryError(WarehouseError):
    """Awaria po stronie magazynu albo przeciążenie: warto spróbować ponownie."""


class WarehouseRejectedError(WarehouseError):
    """Magazyn odrzucił dane (4xx): ponawianie nic nie da, trzeba poprawić zamówienie."""


class WarehouseClient:
    def __init__(self, base_url: str, api_key: str = "", transport: httpx.BaseTransport | None = None) -> None:
        self._http = httpx.Client(
            base_url=base_url,
            timeout=TIMEOUT,
            transport=transport,
            headers={"Authorization": f"Bearer {api_key}"} if api_key else {},
        )

    def send_order(self, payload: dict, *, idempotency_key: str) -> str:
        """Wysyła zamówienie do magazynu i zwraca jego numer referencyjny.

        Idempotency-Key sprawia, że ponowienie po timeoutcie nie utworzy w magazynie drugiej wysyłki.
        """
        response = self._http.post("/orders", json=payload, headers={"Idempotency-Key": idempotency_key})
        if response.status_code >= 500 or response.status_code in KODY_TYMCZASOWE:
            raise WarehouseTemporaryError(f"Magazyn odpowiedział {response.status_code}")
        if response.status_code >= 400:
            raise WarehouseRejectedError(f"Magazyn odrzucił zamówienie: {response.status_code} {response.text[:200]}")
        return response.json()["ref"]
