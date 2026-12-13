"""Klient OpenRouteService: podpowiedzi adresów i trasa dla ciężarówki (profil driving-hgv)."""
import time
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

import httpx

from fracht.pricing import RouteInfo

# Od 24.11.2026 openrouteservice działa pod wspólnym adresem API HeiGIT (stary api.openrouteservice.org zwraca 410).
BASE_URL = "https://api.heigit.org"
SCIEZKA_PODPOWIEDZI = "/pelias/v1/autocomplete"
SCIEZKA_TRASY_HGV = "/openrouteservice/v2/directions/driving-hgv/geojson"
TIMEOUT = httpx.Timeout(10.0, connect=3.0)
KODY_TYMCZASOWE = {408, 429, 500, 502, 503, 504}
KODY_BRAK_DOSTEPU = {401, 403}
OPOZNIENIA_PROB = (0.5, 1.5)  # sekundy przed 2. i 3. próbą
LIMIT_PODPOWIEDZI = 5
WARSTWY_ADRESOW = "locality,localadmin,street,address,postalcode"  # bez obiektów typu pomnik czy pałac
SRODEK_POLSKI = {"focus.point.lat": 52.0, "focus.point.lon": 19.4}  # wyniki z Polski wyżej, zagranica dalej dostępna
WARTOSC_PLATNY = 1
METRY_W_KM = Decimal(1000)
SEKUNDY_W_H = Decimal(3600)


class RoutingError(Exception):
    """Wspólna klasa błędów wyznaczania trasy."""


class RoutingTemporaryError(RoutingError):
    """Serwis tras przeciążony albo niedostępny mimo ponowień."""


class RouteNotFoundError(RoutingError):
    """Nie da się wyznaczyć trasy (np. punkt poza drogami albo ograniczenia ciężarówki)."""


@dataclass(frozen=True)
class Route:
    info: RouteInfo
    geometry: list[list[float]]  # punkty [lat, lon] do narysowania na mapie


class OpenRouteClient:
    def __init__(
        self,
        api_key: str,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http = httpx.Client(base_url=BASE_URL, timeout=TIMEOUT, transport=transport, headers={"Authorization": api_key})
        self._sleep = sleep

    def autocomplete(self, text: str) -> list[dict]:
        response = self._request(
            "GET", SCIEZKA_PODPOWIEDZI, "Nie udało się wyszukać adresu.", params={"text": text, "size": LIMIT_PODPOWIEDZI, "layers": WARSTWY_ADRESOW, **SRODEK_POLSKI}
        )
        return [
            {
                "label": f["properties"]["label"],
                "lat": f["geometry"]["coordinates"][1],
                "lon": f["geometry"]["coordinates"][0],
            }
            for f in response.json()["features"]
        ]

    def route(self, start: tuple[float, float], end: tuple[float, float], *, weight_t: Decimal, height_m: Decimal) -> Route:
        body = {
            "coordinates": [[start[1], start[0]], [end[1], end[0]]],  # ORS przyjmuje [lon, lat]
            "extra_info": ["tollways"],
            "options": {
                "vehicle_type": "hgv",
                "profile_params": {"restrictions": {"weight": float(weight_t), "height": float(height_m)}},
            },
        }
        feature = self._request(
            "POST", SCIEZKA_TRASY_HGV, "Nie udało się wyznaczyć trasy dla ciężarówki między tymi punktami.", json=body
        ).json()["features"][0]
        summary = feature["properties"]["summary"]
        tollways = feature["properties"].get("extras", {}).get("tollways", {}).get("summary", [])
        toll_m = sum(Decimal(str(t["distance"])) for t in tollways if t["value"] == WARTOSC_PLATNY)
        info = RouteInfo(
            distance_km=(Decimal(str(summary["distance"])) / METRY_W_KM).quantize(Decimal("0.1")),
            duration_h=(Decimal(str(summary["duration"])) / SEKUNDY_W_H).quantize(Decimal("0.01")),
            toll_km=(toll_m / METRY_W_KM).quantize(Decimal("0.1")),
        )
        return Route(info, [[lat, lon] for lon, lat in feature["geometry"]["coordinates"]])

    def _request(self, method: str, path: str, error_message: str, **kwargs) -> httpx.Response:
        """Wysyła żądanie; błędy tymczasowe i zerwane połączenia ponawia, błędy danych (4xx) zwraca od razu."""
        for opoznienie in (*OPOZNIENIA_PROB, None):
            try:
                response = self._http.request(method, path, **kwargs)
            except httpx.TransportError as blad:
                if opoznienie is None:
                    raise RoutingTemporaryError("Brak połączenia z serwisem tras.") from blad
                self._sleep(opoznienie)
                continue
            if response.status_code not in KODY_TYMCZASOWE:
                break
            if opoznienie is None:
                raise RoutingTemporaryError(f"Serwis tras odpowiada {response.status_code}, spróbuj za chwilę.")
            self._sleep(opoznienie)
        if response.status_code in KODY_BRAK_DOSTEPU:
            raise RoutingError("Serwis tras odrzucił klucz API.")
        if response.status_code >= 400:
            raise RouteNotFoundError(error_message)
        return response
