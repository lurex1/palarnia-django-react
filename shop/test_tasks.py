import httpx
import pytest
from django.core import mail

from shop import tasks
from shop.documents import render_order_confirmation
from shop.integrations.warehouse import WarehouseClient, WarehouseRejectedError, WarehouseTemporaryError
from shop.services import create_order

pytestmark = pytest.mark.django_db


@pytest.fixture
def order(arabica):
    return create_order(user=None, items_data=[{"product_id": arabica.id, "quantity": 2}]).order


def klient(handler) -> WarehouseClient:
    return WarehouseClient(base_url="https://magazyn.test", transport=httpx.MockTransport(handler))


def test_potwierdzenie_zawiera_pozycje_i_sume(order):
    tekst = render_order_confirmation(order)

    assert f"Zamówienie nr {order.id}" in tekst
    assert "Kawa Arabica × 2" in tekst
    assert "138.00 PLN" in tekst


def test_zadanie_wysyla_mail_i_zapisuje_dokument(order, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path

    sciezka = tasks.send_order_confirmation(order.id)

    assert len(mail.outbox) == 1
    assert str(order.id) in mail.outbox[0].subject
    assert (tmp_path / sciezka).read_text(encoding="utf-8").startswith("Palarnia Rzemieślnicza")


def test_klient_magazynu_wysyla_klucz_idempotencji():
    widziane = {}

    def handler(request):
        widziane["klucz"] = request.headers["Idempotency-Key"]
        return httpx.Response(201, json={"ref": "MAG-1"})

    ref = klient(handler).send_order({"order_id": 7}, idempotency_key="order-7")

    assert ref == "MAG-1"
    assert widziane["klucz"] == "order-7"


def test_blad_5xx_jest_tymczasowy_a_4xx_ostateczny():
    with pytest.raises(WarehouseTemporaryError):
        klient(lambda r: httpx.Response(503)).send_order({}, idempotency_key="k")
    with pytest.raises(WarehouseRejectedError):
        klient(lambda r: httpx.Response(422, json={"detail": "zły adres"})).send_order({}, idempotency_key="k")


def test_zadanie_magazynu_ponawia_po_awarii_i_konczy_sukcesem(order, monkeypatch):
    odpowiedzi = iter([httpx.Response(503), httpx.ConnectError("brak sieci"), httpx.Response(201, json={"ref": "MAG-9"})])

    def handler(request):
        nastepna = next(odpowiedzi)
        if isinstance(nastepna, Exception):
            raise nastepna
        return nastepna

    monkeypatch.setattr(tasks, "warehouse_client", lambda: klient(handler))

    wynik = tasks.push_order_to_warehouse.apply(args=[order.id])

    assert wynik.successful()
    assert wynik.result == "MAG-9"


def test_odrzucenie_przez_magazyn_nie_jest_ponawiane(order, monkeypatch):
    wywolania = []

    def handler(request):
        wywolania.append(1)
        return httpx.Response(422)

    monkeypatch.setattr(tasks, "warehouse_client", lambda: klient(handler))

    wynik = tasks.push_order_to_warehouse.apply(args=[order.id])

    assert wynik.failed()
    assert len(wywolania) == 1


def test_nowe_zamowienie_zleca_zadania_po_zatwierdzeniu_transakcji(arabica, monkeypatch, django_capture_on_commit_callbacks):
    zlecone = []
    monkeypatch.setattr(tasks.send_order_confirmation, "delay", lambda order_id: zlecone.append(("mail", order_id)))
    monkeypatch.setattr(tasks.push_order_to_warehouse, "delay", lambda order_id: zlecone.append(("magazyn", order_id)))

    with django_capture_on_commit_callbacks(execute=True):
        wynik = create_order(user=None, items_data=[{"product_id": arabica.id, "quantity": 1}], idempotency_key="x")
    with django_capture_on_commit_callbacks(execute=True):
        create_order(user=None, items_data=[{"product_id": arabica.id, "quantity": 1}], idempotency_key="x")

    assert zlecone == [("mail", wynik.order.id), ("magazyn", wynik.order.id)]  # powtórka nie zleca drugi raz
