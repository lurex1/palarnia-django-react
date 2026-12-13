from django.conf import settings
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .integrations.openroute import OpenRouteClient, RouteNotFoundError, RoutingError
from .pricing import PricingParams
from .serializers import AddressQuerySerializer, QuoteOutputSerializer, QuoteRequestSerializer
from .services import create_quote


def routing_client() -> OpenRouteClient:
    if not settings.ORS_API_KEY:
        raise RoutingError("Wycena frachtu jest chwilowo niedostępna (brak klucza serwisu tras).")
    return OpenRouteClient(api_key=settings.ORS_API_KEY)


def blad_tras(blad: RoutingError) -> Response:
    kod = status.HTTP_422_UNPROCESSABLE_ENTITY if isinstance(blad, RouteNotFoundError) else status.HTTP_503_SERVICE_UNAVAILABLE
    return Response({"detail": str(blad)}, status=kod)


class AddressSuggestionsView(APIView):
    """Podpowiedzi adresów; zapytanie idzie przez backend, żeby klucz API nie trafił do przeglądarki."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "fracht_adresy"

    def get(self, request):
        query = AddressQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        try:
            return Response(routing_client().autocomplete(query.validated_data["q"]))
        except RoutingError as blad:
            return blad_tras(blad)


class QuoteCreateView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "fracht_wyceny"

    def post(self, request):
        dane = QuoteRequestSerializer(data=request.data)
        dane.is_valid(raise_exception=True)
        v = dane.validated_data
        params = PricingParams(weight_t=v["weight_t"], fuel_price=v["fuel_price"], margin_pct=v["margin_pct"])
        try:
            quote, geometry = create_quote(client=routing_client(), start=v["start"], cel=v["cel"], params=params, height_m=v["height_m"])
        except RoutingError as blad:
            return blad_tras(blad)
        return Response({**QuoteOutputSerializer(quote).data, "geometry": geometry}, status=status.HTTP_201_CREATED)
