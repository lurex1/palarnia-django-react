from decimal import Decimal

from .integrations.openroute import OpenRouteClient
from .models import FreightQuote
from .pricing import PricingParams, calculate_quote


def create_quote(*, client: OpenRouteClient, start: dict, cel: dict, params: PricingParams, height_m: Decimal) -> tuple[FreightQuote, list]:
    """Wyznacza trasę ciężarówki, liczy koszty i zapisuje wycenę. Zwraca wycenę i geometrię trasy do mapy."""
    route = client.route((start["lat"], start["lon"]), (cel["lat"], cel["lon"]), weight_t=params.weight_t, height_m=height_m)
    quote = calculate_quote(route.info, params)
    saved = FreightQuote.objects.create(
        origin_label=start["label"],
        origin_lat=start["lat"],
        origin_lon=start["lon"],
        destination_label=cel["label"],
        destination_lat=cel["lat"],
        destination_lon=cel["lon"],
        weight_t=params.weight_t,
        height_m=height_m,
        distance_km=route.info.distance_km,
        duration_h=route.info.duration_h,
        toll_km=route.info.toll_km,
        fuel_cost=quote.fuel_cost,
        toll_cost=quote.toll_cost,
        driver_cost=quote.driver_cost,
        cost_total=quote.cost_total,
        margin=quote.margin,
        price_net=quote.price_net,
    )
    return saved, route.geometry
