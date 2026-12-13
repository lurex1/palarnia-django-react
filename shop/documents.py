from django.utils import timezone

from .models import Order


def render_order_confirmation(order: Order) -> str:
    """Tekstowe potwierdzenie zamówienia (załącznik do maila i plik w archiwum)."""
    linie = [
        "Palarnia Rzemieślnicza — potwierdzenie zamówienia",
        f"Zamówienie nr {order.id} z dnia {timezone.localtime(order.created_at):%d.%m.%Y %H:%M}",
        "",
    ]
    for item in order.items.select_related("product"):
        linie.append(f"{item.product.name} × {item.quantity}  {item.unit_price * item.quantity:.2f} PLN")
    linie += ["", f"Razem: {order.total_price:.2f} PLN"]
    return "\n".join(linie) + "\n"
