import logging
from pathlib import Path

import httpx
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .documents import render_order_confirmation
from .integrations.warehouse import WarehouseClient, WarehouseTemporaryError
from .models import Order

logger = logging.getLogger(__name__)
MAKS_PROB = 5
FOLDER_POTWIERDZEN = "potwierdzenia"


def warehouse_client() -> WarehouseClient:
    return WarehouseClient(base_url=settings.WAREHOUSE_API_URL, api_key=settings.WAREHOUSE_API_KEY)


@shared_task
def send_order_confirmation(order_id: int) -> str:
    """Zapisuje potwierdzenie zamówienia jako plik i wysyła je mailem. Zwraca ścieżkę względną pliku."""
    order = Order.objects.get(pk=order_id)
    tekst = render_order_confirmation(order)

    sciezka = Path(FOLDER_POTWIERDZEN) / f"zamowienie-{order.id}.txt"
    plik = Path(settings.MEDIA_ROOT) / sciezka
    plik.parent.mkdir(parents=True, exist_ok=True)
    plik.write_text(tekst, encoding="utf-8")

    send_mail(f"Potwierdzenie zamówienia nr {order.id}", tekst, settings.DEFAULT_FROM_EMAIL, [settings.SHOP_ORDERS_EMAIL])
    logger.info("potwierdzenie_wyslane", extra={"order_id": order.id})
    return str(sciezka)


@shared_task(
    autoretry_for=(WarehouseTemporaryError, httpx.TransportError),
    retry_backoff=True,  # 1 s, 2 s, 4 s... między próbami
    retry_jitter=True,
    max_retries=MAKS_PROB,
)
def push_order_to_warehouse(order_id: int) -> str:
    """Przekazuje zamówienie do zewnętrznego magazynu. Błędy tymczasowe są ponawiane, odrzucenie (4xx) nie."""
    order = Order.objects.prefetch_related("items__product").get(pk=order_id)
    payload = {
        "order_id": order.id,
        "items": [{"sku": item.product.slug, "quantity": item.quantity} for item in order.items.all()],
    }
    ref = warehouse_client().send_order(payload, idempotency_key=f"order-{order.id}")
    logger.info("zamowienie_w_magazynie", extra={"order_id": order.id, "ref": ref})
    return ref
