import pytest

from leak_reporting.cost import CostParameters, annual_cost_eur, annual_energy_kwh, priority


def test_exemple_de_reference():
    # 100 l/min, 8000 h, 0,11 kWh/Nm³, 0,15 €/kWh
    # = 0,1 Nm³/min × 60 × 8000 × 0,11 = 5280 kWh → 792 €
    p = CostParameters(8000, 0.11, 0.15)
    assert annual_energy_kwh(100, p) == pytest.approx(5280)
    assert annual_cost_eur(100, p) == pytest.approx(792)


def test_cout_nul_sans_fuite():
    assert annual_cost_eur(0, CostParameters()) == 0


def test_debit_negatif_refuse():
    with pytest.raises(ValueError):
        annual_cost_eur(-1, CostParameters())


def test_priorites():
    p = CostParameters(high_priority_eur=1000, medium_priority_eur=300)
    assert priority(1500, p) == 'haute'
    assert priority(1000, p) == 'haute'
    assert priority(500, p) == 'moyenne'
    assert priority(100, p) == 'basse'


def test_seuils_incoherents_refuses():
    with pytest.raises(ValueError):
        CostParameters(high_priority_eur=100, medium_priority_eur=300)
