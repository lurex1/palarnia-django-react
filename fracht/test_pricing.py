from decimal import Decimal

import pytest

from fracht.pricing import PricingParams, RouteInfo, calculate_quote

TRASA = RouteInfo(distance_km=Decimal("500"), duration_h=Decimal("7"), toll_km=Decimal("300"))


def test_wycena_sumuje_paliwo_myto_kierowce_i_narzut():
    wycena = calculate_quote(TRASA, PricingParams())

    assert wycena.fuel_cost == Decimal("840.00")  # 500 km × 30 l/100 km × 5,60 zł
    assert wycena.toll_cost == Decimal("159.00")  # 300 km płatnych × 0,53 zł
    assert wycena.driver_cost == Decimal("245.00")  # 7 h × 35 zł
    assert wycena.cost_total == Decimal("1244.00")
    assert wycena.margin == Decimal("186.60")  # 15% narzutu na koszt
    assert wycena.price_net == Decimal("1430.60")


def test_pojazd_do_3_5_t_nie_placi_e_toll():
    wycena = calculate_quote(TRASA, PricingParams(weight_t=Decimal("3.5")))

    assert wycena.toll_cost == Decimal("0.00")


def test_ujemna_cena_paliwa_jest_odrzucana():
    with pytest.raises(ValueError):
        calculate_quote(TRASA, PricingParams(fuel_price=Decimal("-1")))
