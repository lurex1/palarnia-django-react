from decimal import Decimal

import pytest

from shop.models import Product


@pytest.fixture
def arabica(db) -> Product:
    return Product.objects.create(name="Kawa Arabica", slug="kawa-arabica", price=Decimal("69.00"), stock=10)


@pytest.fixture
def robusta(db) -> Product:
    return Product.objects.create(name="Kawa Robusta", slug="kawa-robusta", price=Decimal("49.00"), stock=3)
