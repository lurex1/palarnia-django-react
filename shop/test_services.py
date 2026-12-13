from decimal import Decimal

import pytest
from rest_framework.exceptions import ValidationError

from shop.models import Order, Product
from shop.services import create_order

pytestmark = pytest.mark.django_db


def test_zamowienie_zmniejsza_stan_i_liczy_sume(arabica, robusta):
    order, created = create_order(
        user=None,
        items_data=[{"product_id": arabica.id, "quantity": 2}, {"product_id": robusta.id, "quantity": 1}],
    )

    arabica.refresh_from_db()
    robusta.refresh_from_db()
    assert order.total_price == Decimal("187.00")
    assert (arabica.stock, robusta.stock) == (8, 2)
    assert order.items.count() == 2
    assert created is True


def test_brak_towaru_nie_zmienia_bazy(arabica, robusta):
    with pytest.raises(ValidationError):
        create_order(
            user=None,
            items_data=[{"product_id": arabica.id, "quantity": 2}, {"product_id": robusta.id, "quantity": 99}],
        )

    arabica.refresh_from_db()
    assert arabica.stock == 10  # pierwsza pozycja też wycofana (transakcja)
    assert Order.objects.count() == 0


def test_nieaktywny_produkt_jest_odrzucany(arabica):
    Product.objects.filter(pk=arabica.pk).update(is_active=False)

    with pytest.raises(ValidationError):
        create_order(user=None, items_data=[{"product_id": arabica.id, "quantity": 1}])


def test_ten_sam_klucz_idempotencji_nie_tworzy_drugiego_zamowienia(arabica):
    items = [{"product_id": arabica.id, "quantity": 2}]

    first = create_order(user=None, items_data=items, idempotency_key="klik-123")
    second = create_order(user=None, items_data=items, idempotency_key="klik-123")

    arabica.refresh_from_db()
    assert first.order.id == second.order.id
    assert (first.created, second.created) == (True, False)
    assert arabica.stock == 8  # towar zdjęty tylko raz
    assert Order.objects.count() == 1
