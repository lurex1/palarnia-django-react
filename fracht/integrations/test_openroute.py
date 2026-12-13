import json
from decimal import Decimal

import httpx
import pytest

from fracht.integrations.openroute import OpenRouteClient, RouteNotFoundError, RoutingError, RoutingTemporaryError

TRASA_ORS = {
    "features": [
        {
            "geometry": {"coordinates": [[21.01, 52.23], [19.94, 50.06]]},
            "properties": {
                "summary": {"distance": 295400.0, "duration": 14400.0},
                "extras": {"tollways": {"summary": [{"value": 0, "distance": 95400.0}, {"value": 1, "distance": 200000.0}]}},
            },
        }
    ]
}


def klient(handler) -> OpenRouteClient:
    return OpenRouteClient(api_key="klucz", transport=httpx.MockTransport(handler), sleep=lambda s: None)


def test_podpowiedzi_adresow_zwracaja_etykiete_i_wspolrzedne():
    def handler(request):
        assert request.url.params["text"] == "Kraków"
        return httpx.Response(200, json={"features": [{"properties": {"label": "Kraków, MA, Polska"}, "geometry": {"coordinates": [19.94, 50.06]}}]})

    wyniki = klient(handler).autocomplete("Kraków")

    assert wyniki == [{"label": "Kraków, MA, Polska", "lat": 50.06, "lon": 19.94}]


def test_trasa_ciezarowki_wysyla_ograniczenia_i_liczy_odcinki_platne():
    wyslane = {}

    def handler(request):
        wyslane["url"] = str(request.url)
        wyslane["body"] = json.loads(request.content)
        return httpx.Response(200, json=TRASA_ORS)

    trasa = klient(handler).route((52.23, 21.01), (50.06, 19.94), weight_t=Decimal("40"), height_m=Decimal("4"))

    assert "driving-hgv" in wyslane["url"]
    assert wyslane["body"]["coordinates"] == [[21.01, 52.23], [19.94, 50.06]]
    assert wyslane["body"]["options"]["profile_params"]["restrictions"] == {"weight": 40.0, "height": 4.0}
    assert trasa.info.distance_km == Decimal("295.4")
    assert trasa.info.duration_h == Decimal("4.00")
    assert trasa.info.toll_km == Decimal("200.0")
    assert trasa.geometry == [[52.23, 21.01], [50.06, 19.94]]  # kolejność lat, lon dla mapy


def test_awaria_serwera_jest_ponawiana():
    odpowiedzi = iter([httpx.Response(503), httpx.Response(200, json=TRASA_ORS)])

    trasa = klient(lambda r: next(odpowiedzi)).route((52.23, 21.01), (50.06, 19.94), weight_t=Decimal("40"), height_m=Decimal("4"))

    assert trasa.info.distance_km == Decimal("295.4")


def test_ciagla_awaria_konczy_sie_bledem_tymczasowym():
    with pytest.raises(RoutingTemporaryError):
        klient(lambda r: httpx.Response(429)).route((52.23, 21.01), (50.06, 19.94), weight_t=Decimal("40"), height_m=Decimal("4"))


def test_brak_trasy_dla_ciezarowki_to_blad_bez_ponawiania():
    wywolania = []

    def handler(request):
        wywolania.append(1)
        return httpx.Response(404, json={"error": {"code": 2010, "message": "Could not find routable point"}})

    with pytest.raises(RouteNotFoundError):
        klient(handler).route((0.0, 0.0), (50.06, 19.94), weight_t=Decimal("40"), height_m=Decimal("4"))
    assert len(wywolania) == 1


def test_zly_klucz_api_to_osobny_blad():
    with pytest.raises(RoutingError) as blad:
        klient(lambda r: httpx.Response(403)).autocomplete("Kraków")

    assert not isinstance(blad.value, RouteNotFoundError)
