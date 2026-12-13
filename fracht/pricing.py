"""Kalkulacja kosztu frachtu: paliwo, myto e-TOLL, kierowca i narzut. Czysta logika, bez bazy i sieci."""
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

GROSZ = Decimal("0.01")
SETKA = Decimal("100")
LIMIT_E_TOLL_T = Decimal("3.5")  # e-TOLL płacą pojazdy o DMC powyżej 3,5 t


@dataclass(frozen=True)
class RouteInfo:
    distance_km: Decimal
    duration_h: Decimal
    toll_km: Decimal  # długość odcinków płatnych na trasie


@dataclass(frozen=True)
class PricingParams:
    """Stawki przykładowe; w formularzu wyceny można je zmienić."""

    weight_t: Decimal = Decimal("40")
    fuel_l_per_100km: Decimal = Decimal("30")
    fuel_price: Decimal = Decimal("5.60")  # zł netto za litr ON
    toll_rate_per_km: Decimal = Decimal("0.53")  # zł/km, ciężarówka > 12 t
    driver_rate_per_h: Decimal = Decimal("35")
    margin_pct: Decimal = Decimal("15")


@dataclass(frozen=True)
class Quote:
    fuel_cost: Decimal
    toll_cost: Decimal
    driver_cost: Decimal
    cost_total: Decimal
    margin: Decimal
    price_net: Decimal


def _zl(kwota: Decimal) -> Decimal:
    return kwota.quantize(GROSZ, rounding=ROUND_HALF_UP)


def _waliduj(params: PricingParams) -> None:
    for nazwa, wartosc in vars(params).items():
        if wartosc < 0:
            raise ValueError(f"Parametr {nazwa} nie może być ujemny.")


def calculate_quote(route: RouteInfo, params: PricingParams) -> Quote:
    _waliduj(params)
    fuel = _zl(route.distance_km * params.fuel_l_per_100km / SETKA * params.fuel_price)
    toll = _zl(route.toll_km * params.toll_rate_per_km) if params.weight_t > LIMIT_E_TOLL_T else _zl(Decimal(0))
    driver = _zl(route.duration_h * params.driver_rate_per_h)
    cost = fuel + toll + driver
    margin = _zl(cost * params.margin_pct / SETKA)
    return Quote(fuel, toll, driver, cost, margin, cost + margin)
