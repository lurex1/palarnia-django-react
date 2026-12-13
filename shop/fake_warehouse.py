"""Atrapa zewnętrznego API magazynu do pracy lokalnej i dema (prawdziwy magazyn podmieniasz WAREHOUSE_API_URL)."""
import uuid

from django.core.cache import cache
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

CZAS_PAMIETANIA_KLUCZA = 24 * 60 * 60


class FakeWarehouseOrdersView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        klucz = request.headers.get("Idempotency-Key")
        if not klucz:
            return Response({"detail": "Brak nagłówka Idempotency-Key."}, status=status.HTTP_400_BAD_REQUEST)
        ref = cache.get_or_set(f"fake-warehouse:{klucz}", lambda: f"MAG-{uuid.uuid4().hex[:8].upper()}", CZAS_PAMIETANIA_KLUCZA)
        return Response({"ref": ref}, status=status.HTTP_201_CREATED)
