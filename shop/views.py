from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Order, Product
from .serializers import CreateOrderSerializer, OrderOutputSerializer, ProductSerializer
from .services import create_order

MAX_DLUGOSC_KLUCZA = 64


class ProductListView(generics.ListAPIView):
    queryset = Product.objects.filter(is_active=True).order_by("id")
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]


class ProductDetailView(generics.RetrieveAPIView):
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"


class OrderListCreateView(APIView):
    """POST: składanie zamówienia (każdy). GET: lista zamówień (tylko obsługa sklepu)."""

    def get_permissions(self):
        return [IsAdminUser()] if self.request.method == "GET" else [AllowAny()]

    def get(self, request):
        # prefetch_related: 3 zapytania (zamówienia, pozycje, produkty) zamiast 1 + N + N·M.
        orders = Order.objects.prefetch_related("items__product").order_by("-created_at")[:50]
        return Response(OrderOutputSerializer(orders, many=True).data)

    def post(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        klucz = request.headers.get("Idempotency-Key", "").strip()[:MAX_DLUGOSC_KLUCZA] or None

        user = request.user if request.user.is_authenticated else None
        order, created = create_order(
            user=user,
            items_data=serializer.validated_data["items"],
            idempotency_key=klucz,
        )
        kod = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(OrderOutputSerializer(order).data, status=kod)
