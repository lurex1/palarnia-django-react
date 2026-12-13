from decimal import Decimal

from rest_framework import serializers

from .models import FreightQuote
from .pricing import PricingParams

DOMYSLNE = PricingParams()


class PlaceSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=255)
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)


class QuoteRequestSerializer(serializers.Serializer):
    start = PlaceSerializer()
    cel = PlaceSerializer()
    weight_t = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=Decimal("1"), max_value=Decimal("60"))
    height_m = serializers.DecimalField(max_digits=4, decimal_places=2, min_value=Decimal("1"), max_value=Decimal("4.5"))
    fuel_price = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=Decimal("0"), max_value=Decimal("20"), default=DOMYSLNE.fuel_price)
    margin_pct = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=Decimal("0"), max_value=Decimal("100"), default=DOMYSLNE.margin_pct)


class AddressQuerySerializer(serializers.Serializer):
    q = serializers.CharField(min_length=3, max_length=100)


class QuoteOutputSerializer(serializers.ModelSerializer):
    class Meta:
        model = FreightQuote
        fields = [
            "id",
            "origin_label",
            "destination_label",
            "weight_t",
            "distance_km",
            "duration_h",
            "toll_km",
            "fuel_cost",
            "toll_cost",
            "driver_cost",
            "cost_total",
            "margin",
            "price_net",
            "created_at",
        ]
