# Palarnia Rzemieślnicza — sklep z kawą (Django REST Framework + React)

Sklep internetowy z kawą zbudowany jako projekt do nauki pełnego stosu: API w Django REST Framework,
frontend w React z TanStack Query, zadania w tle w Celery i integracja z zewnętrznym API magazynu.
Kod, interfejs i komunikaty są po polsku.

**Demo na żywo:** [palarnia-sklep.vercel.app](https://palarnia-sklep.vercel.app) (sklep) ·
[palarnia-sklep.vercel.app/fracht](https://palarnia-sklep.vercel.app/fracht) (wycena frachtu) ·
[palarnia-api.vercel.app/api/products/](https://palarnia-api.vercel.app/api/products/) (API).
Zamówienia są prawdziwe w sensie technicznym (trafiają do bazy, zmniejszają stan), ale sklep jest pokazowy: nic nie zostanie wysłane.

## Co pokazuje ten projekt

| Obszar | Gdzie w kodzie | Co dokładnie |
|---|---|---|
| Warstwa serwisowa i transakcje | `shop/services.py` | `create_order` w `transaction.atomic`, blokada wierszy `select_for_update()` w stałej kolejności, żeby dwa równoległe zamówienia nie sprzedały tego samego towaru |
| Idempotencja | `shop/services.py`, `shop/views.py` | nagłówek `Idempotency-Key`: podwójne kliknięcie albo ponowienie po zerwanym połączeniu zwraca to samo zamówienie (200 zamiast 201), towar schodzi z magazynu raz; wyścig dwóch żądań kończy unikalny indeks |
| Optymalizacja ORM | `shop/views.py` | `GET /api/orders/` z `prefetch_related("items__product")`: 3 zapytania niezależnie od liczby zamówień (test sprawdza to `CaptureQueriesContext`), indeks na dacie zamówienia |
| Celery | `shop/tasks.py`, `config/celery.py` | po zatwierdzeniu transakcji (`transaction.on_commit`) zlecane są: potwierdzenie zamówienia (plik + mail) i przekazanie zamówienia do magazynu |
| Integracja z zewnętrznym API | `shop/integrations/warehouse.py` | klient `httpx` z timeoutami, podział błędów na tymczasowe (5xx, 408, 429, błąd sieci: ponawiane z wykładniczym opóźnieniem) i ostateczne (4xx: bez ponawiania), klucz idempotencji wysyłany do magazynu |
| Generowanie dokumentów | `shop/documents.py` | tekstowe potwierdzenie zamówienia zapisywane w `media/potwierdzenia/` |
| React | `sklep-frontend/src` | komponenty funkcyjne, `useQuery` dla produktów, `useMutation` dla zamówienia z odświeżeniem stanów magazynowych (`invalidateQueries`), blokada podwójnego wysłania |
| Mapy i geodane | `fracht/integrations/openroute.py`, `sklep-frontend/src/fracht/` | wycena frachtu: podpowiedzi adresów, trasa dla ciężarówki z OpenRouteService (profil `driving-hgv` z tonażem i wysokością pojazdu), odcinki płatne pod e-TOLL, trasa na mapie Leaflet/OpenStreetMap |
| Finanse | `fracht/pricing.py` | koszt paliwa, myta e-TOLL (tylko powyżej 3,5 t), kierowcy i narzut liczone na `Decimal` z zaokrągleniem do grosza; czysta logika testowana bez bazy i sieci |
| Limity zapytań | `fracht/views.py`, `config/settings.py` | endpointy wyceny zużywają limitowane API, więc mają `ScopedRateThrottle`; liczniki w cache w bazie, wspólnym dla wszystkich instancji serverless |
| Testy | `shop/test_*.py`, `fracht/test_*.py`, `sklep-frontend/src/api.test.js` | pytest-django (serwis, API, zadania, integracja, liczba zapytań) i Vitest; uruchamiane w GitHub Actions przy każdym pushu |

## Architektura

```
React (Vite) ──HTTP──▶ DRF views ──▶ services.create_order ──▶ PostgreSQL/SQLite
   TanStack Query        │              (transakcja + blokady)
                         │                    │ on_commit
                         ▼                    ▼
                    serializers         Celery: send_order_confirmation (dokument + mail)
                                                push_order_to_warehouse ──▶ API magazynu
                                                (retry + Idempotency-Key)
```

Widoki są cienkie: walidują dane serializerem i wołają usługę. Logika biznesowa siedzi w `services.py`,
efekty uboczne (mail, magazyn) w zadaniach Celery, a komunikacja z obcym API w osobnym kliencie.

## API

| Metoda | Adres | Opis |
|---|---|---|
| GET | `/api/products/` | lista aktywnych produktów |
| GET | `/api/products/<slug>/` | karta produktu |
| POST | `/api/orders/` | złożenie zamówienia; nagłówek `Idempotency-Key` opcjonalny |
| GET | `/api/orders/` | lista zamówień z pozycjami (tylko obsługa sklepu) |
| GET | `/api/fracht/adresy/?q=` | podpowiedzi adresów (klucz API zostaje na serwerze) |
| POST | `/api/fracht/wyceny/` | wycena frachtu: trasa ciężarówki, rozbicie kosztów, geometria do mapy |
| POST | `/api/fake-warehouse/orders` | lokalna atrapa API magazynu do dema |

## Uruchomienie

Backend (Python 3.12+):

```bash
python -m venv venv
venv\Scripts\activate          # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createcachetable
python manage.py loaddata produkty
python manage.py runserver
```

Frontend (Node 22):

```bash
cd sklep-frontend
npm install
npm run dev                     # http://localhost:5173
```

Domyślnie zadania Celery wykonują się od razu w procesie Django (`CELERY_EAGER=1`), więc do nauki nie trzeba Redisa.
Z prawdziwą kolejką:

```bash
set CELERY_EAGER=0              # Linux/macOS: export CELERY_EAGER=0
celery -A config worker -l info --pool=solo   # --pool=solo na Windowsie
```

## Wdrożenie (Vercel + Supabase)

- Backend: Django jako funkcja Pythona na Vercelu (`api/index.py`, `vercel.json`), baza Postgres w Supabase
  przez pooler transakcyjny (`DATABASE_URL`, osobny schemat i użytkownik tylko dla sklepu).
- Zadania Celery działają w trybie eager, bo Vercel nie utrzymuje stałego workera ani Redisa;
  kod zadań jest ten sam, a z prawdziwą kolejką uruchamia się go na zwykłym serwerze (`CELERY_EAGER=0`).
- Frontend: osobny projekt Vercel z `VITE_API_URL` wskazującym na API.

## Testy

```bash
pytest                          # backend
cd sklep-frontend && npm test   # frontend
```

## Zmienne środowiskowe

| Zmienna | Domyślnie | Opis |
|---|---|---|
| `DJANGO_SECRET_KEY` | klucz deweloperski | ustaw własny poza komputerem lokalnym |
| `DJANGO_DEBUG` | `1` | `0` na produkcji |
| `CELERY_EAGER` | `1` | `0` = zadania idą do kolejki |
| `CELERY_BROKER_URL` | `memory://` lub `redis://localhost:6379/0` | broker Celery |
| `WAREHOUSE_API_URL` | lokalna atrapa | adres API magazynu |
| `WAREHOUSE_API_KEY` | pusty | klucz do API magazynu |
| `ORS_API_KEY` | pusty | klucz OpenRouteService (wycena frachtu); lokalnie w pliku `.env` |

## Praca z asystentem AI

Projekt powstawał z pomocą asystentów AI (Gemini, Claude) do prototypowania, pisania testów i przeglądu kodu.
Każdą zmianę sprawdzały testy, a decyzje (blokady, idempotencja, podział błędów integracji) są opisane w kodzie.
