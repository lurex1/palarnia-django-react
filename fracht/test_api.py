import httpx
import pytest
from django.core.cache import cache
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from fracht import views
from fracht.integrations.openroute import OpenRouteClient
from fracht.integrations.test_openroute import TRASA_ORS
from fracht.models import FreightQuote

pytestmark = pytest.mark.django_db

ZLECENIE = {
    "start": {"label": "Warszawa", "lat": 52.23, "lon": 21.01},
    "cel": {"label": "Kraków", "lat": 50.06, "lon": 19.94},
    "weight_t": "40",
    "height_m": "4",
}


@pytest.fixture
def api() -> APIClient:
    cache.clear()  # liczniki limitu zapytań nie przechodzą między testami
    return APIClient()


@pytest.fixture
def ors(monkeypatch):
    """Podmienia tylko zewnętrzny serwis tras; odpowiedzi ustawia test."""
    stan = {"handler": lambda r: httpx.Response(200, json=TRASA_ORS)}
    monkeypatch.setattr(
        views,
        "routing_client",
        lambda: OpenRouteClient(api_key="k", transport=httpx.MockTransport(lambda r: stan["handler"](r)), sleep=lambda s: None),
    )
    return stan


def test_wycena_zwraca_koszty_trase_i_zapisuje_sie_w_bazie(api, ors):
    response = api.post("/api/fracht/wyceny/", ZLECENIE, format="json")

    assert response.status_code == 201
    assert response.data["distance_km"] == "295.4"
    assert response.data["toll_km"] == "200.0"
    assert response.data["price_net"] == "853.61"  # paliwo 496,27 + myto 106 + kierowca 140 + 15%
    assert len(response.data["geometry"]) == 2
    assert FreightQuote.objects.get().destination_label == "Kraków"


def test_wlasna_cena_paliwa_i_marza_zmieniaja_wycene(api, ors):
    response = api.post("/api/fracht/wyceny/", {**ZLECENIE, "fuel_price": "6.00", "margin_pct": "0"}, format="json")

    assert response.status_code == 201
    assert response.data["margin"] == "0.00"
    assert response.data["fuel_cost"] == "531.72"  # 295,4 km × 30 l/100 km × 6,00 zł


def test_bledne_wspolrzedne_zwracaja_400(api, ors):
    response = api.post("/api/fracht/wyceny/", {**ZLECENIE, "cel": {"label": "X", "lat": 200, "lon": 19}}, format="json")

    assert response.status_code == 400


def test_brak_trasy_zwraca_422(api, ors):
    ors["handler"] = lambda r: httpx.Response(404, json={"error": {"code": 2010}})

    response = api.post("/api/fracht/wyceny/", ZLECENIE, format="json")

    assert response.status_code == 422
    assert FreightQuote.objects.count() == 0


def test_awaria_serwisu_tras_zwraca_503(api, ors):
    ors["handler"] = lambda r: httpx.Response(503)

    response = api.post("/api/fracht/wyceny/", ZLECENIE, format="json")

    assert response.status_code == 503


def test_podpowiedzi_adresow(api, ors):
    ors["handler"] = lambda r: httpx.Response(200, json={"features": [{"properties": {"label": "Kraków"}, "geometry": {"coordinates": [19.94, 50.06]}}]})

    response = api.get("/api/fracht/adresy/", {"q": "Krak"})

    assert response.status_code == 200
    assert response.data[0]["label"] == "Kraków"


def test_za_krotkie_zapytanie_o_adres_zwraca_400(api, ors):
    response = api.get("/api/fracht/adresy/", {"q": "Kr"})

    assert response.status_code == 400


def test_limit_zapytan_o_wyceny(api, ors, monkeypatch):
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"fracht_wyceny": "2/min", "fracht_adresy": "60/min"})

    kody = [api.post("/api/fracht/wyceny/", ZLECENIE, format="json").status_code for _ in range(3)]

    assert kody == [201, 201, 429]


def test_bez_klucza_serwisu_tras_zwraca_503(api, settings):
    settings.ORS_API_KEY = ""

    response = api.get("/api/fracht/adresy/", {"q": "Krak"})

    assert response.status_code == 503
