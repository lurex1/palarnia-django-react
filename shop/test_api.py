import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from shop.models import Order
from shop.services import create_order

pytestmark = pytest.mark.django_db


@pytest.fixture
def api() -> APIClient:
    return APIClient()


def zamow(api, items, klucz=None):
    naglowki = {"HTTP_IDEMPOTENCY_KEY": klucz} if klucz else {}
    return api.post("/api/orders/", {"items": items}, format="json", **naglowki)


def test_poprawne_zamowienie_zwraca_201_i_zmniejsza_stan(api, arabica):
    response = zamow(api, [{"product_id": arabica.id, "quantity": 3}])

    arabica.refresh_from_db()
    assert response.status_code == 201
    assert response.data["total_price"] == "207.00"
    assert arabica.stock == 7


def test_zamowienie_ponad_stan_zwraca_400_i_nie_zmienia_bazy(api, arabica):
    response = zamow(api, [{"product_id": arabica.id, "quantity": 11}])

    arabica.refresh_from_db()
    assert response.status_code == 400
    assert arabica.stock == 10
    assert Order.objects.count() == 0


def test_bledne_dane_zwracaja_400(api):
    response = zamow(api, [{"product_id": "abc", "quantity": 0}])

    assert response.status_code == 400


def test_ponowione_zadanie_z_kluczem_zwraca_to_samo_zamowienie(api, arabica):
    pierwsze = zamow(api, [{"product_id": arabica.id, "quantity": 1}], klucz="abc-1")
    drugie = zamow(api, [{"product_id": arabica.id, "quantity": 1}], klucz="abc-1")

    assert (pierwsze.status_code, drugie.status_code) == (201, 200)
    assert pierwsze.data["id"] == drugie.data["id"]
    assert Order.objects.count() == 1


def test_lista_produktow_to_jedno_zapytanie(api, arabica, robusta, django_assert_num_queries):
    with django_assert_num_queries(1):
        response = api.get("/api/products/")

    assert response.status_code == 200
    assert len(response.data) == 2


def test_lista_zamowien_tylko_dla_obslugi(api):
    response = api.get("/api/orders/")

    assert response.status_code == 403


def test_lista_zamowien_bez_n_plus_1(api, arabica, admin_user):
    api.force_authenticate(admin_user)
    for _ in range(5):
        create_order(user=None, items_data=[{"product_id": arabica.id, "quantity": 1}])

    with CaptureQueriesContext(connection) as zapytania:
        response = api.get("/api/orders/")

    assert response.status_code == 200
    assert len(response.data) == 5
    assert response.data[0]["items"][0]["product_name"] == "Kawa Arabica"
    assert len(zapytania) == 3  # zamówienia + pozycje + produkty, niezależnie od liczby zamówień


def test_atrapa_magazynu_dla_tego_samego_klucza_zwraca_ten_sam_numer(api):
    pierwsza = api.post("/api/fake-warehouse/orders", {"order_id": 1}, format="json", HTTP_IDEMPOTENCY_KEY="order-1")
    druga = api.post("/api/fake-warehouse/orders", {"order_id": 1}, format="json", HTTP_IDEMPOTENCY_KEY="order-1")

    assert pierwsza.status_code == 201
    assert pierwsza.data["ref"] == druga.data["ref"]


def test_atrapa_magazynu_wymaga_klucza(api):
    response = api.post("/api/fake-warehouse/orders", {"order_id": 1}, format="json")

    assert response.status_code == 400
