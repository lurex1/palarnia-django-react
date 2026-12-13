from decimal import Decimal
from typing import NamedTuple

from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError

from . import tasks
from .models import Order, OrderItem, Product


class OrderResult(NamedTuple):
    order: Order
    created: bool  # False = zwrócono wcześniejsze zamówienie z tym samym kluczem idempotencji


def create_order(*, user, items_data: list[dict], idempotency_key: str | None = None) -> OrderResult:
    """Składa zamówienie. Ten sam klucz idempotencji zawsze zwraca to samo zamówienie (towar schodzi raz)."""
    if idempotency_key:
        existing = Order.objects.filter(idempotency_key=idempotency_key).first()
        if existing:
            return OrderResult(existing, False)
    try:
        order = _create_order_atomic(user=user, items_data=items_data, idempotency_key=idempotency_key)
    except IntegrityError:
        # Dwa równoległe żądania z tym samym kluczem: drugie przegrało wyścig, oddajemy zamówienie pierwszego.
        if not idempotency_key:
            raise
        return OrderResult(Order.objects.get(idempotency_key=idempotency_key), False)
    transaction.on_commit(lambda: _schedule_order_tasks(order.id))
    return OrderResult(order, True)


def _schedule_order_tasks(order_id: int) -> None:
    """Ciężka praca (mail, dokument, magazyn) idzie do Celery, żeby nie blokować odpowiedzi „Kupuję”."""
    tasks.send_order_confirmation.delay(order_id)
    tasks.push_order_to_warehouse.delay(order_id)


@transaction.atomic
def _create_order_atomic(*, user, items_data: list[dict], idempotency_key: str | None) -> Order:
    product_ids = sorted(item["product_id"] for item in items_data)
    # Blokada wierszy w stałej kolejności: dwa zamówienia na ten sam towar nie sprzedadzą go podwójnie.
    products = {
        p.id: p
        for p in Product.objects.select_for_update().filter(id__in=product_ids, is_active=True).order_by("id")
    }

    order = Order.objects.create(user=user, idempotency_key=idempotency_key)
    total_price = Decimal("0.00")
    order_items = []

    for item in items_data:
        product = products.get(item["product_id"])
        if not product:
            raise ValidationError(f"Produkt o ID {item['product_id']} nie istnieje.")

        quantity = item["quantity"]
        if product.stock < quantity:
            raise ValidationError(
                f"Brak wystarczającej ilości produktu: {product.name} (dostępne: {product.stock})."
            )

        product.stock -= quantity
        product.save(update_fields=["stock"])
        order_items.append(OrderItem(order=order, product=product, quantity=quantity, unit_price=product.price))
        total_price += product.price * quantity

    OrderItem.objects.bulk_create(order_items)
    order.total_price = total_price
    order.save(update_fields=["total_price"])
    return order
