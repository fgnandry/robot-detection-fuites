"""Calcul du coût annuel d'une fuite d'air comprimé.

Coût (€/an) = débit (Nm³/min) × 60 × heures sous pression par an
              × énergie spécifique (kWh/Nm³) × prix de l'électricité (€/kWh)

Ce module n'utilise pas ROS : il se teste et se réutilise seul.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class CostParameters:
    hours_per_year: float = 8000.0          # heures pendant lesquelles le réseau est sous pression
    specific_energy_kwh_per_nm3: float = 0.11  # valeur typique 0,10 à 0,12 ; mettre celle des compresseurs du site
    electricity_price_eur_per_kwh: float = 0.15
    high_priority_eur: float = 1000.0       # au-dessus : priorité haute
    medium_priority_eur: float = 300.0      # au-dessus : priorité moyenne

    def __post_init__(self):
        for name in ('hours_per_year', 'specific_energy_kwh_per_nm3', 'electricity_price_eur_per_kwh'):
            if getattr(self, name) < 0:
                raise ValueError(f'{name} doit être positif')
        if self.medium_priority_eur > self.high_priority_eur:
            raise ValueError('le seuil "moyenne" doit être inférieur au seuil "haute"')


def annual_energy_kwh(flow_l_min: float, params: CostParameters) -> float:
    """Énergie électrique perdue par an (kWh) pour un débit de fuite en l/min (air libre)."""
    if flow_l_min < 0:
        raise ValueError('le débit de fuite ne peut pas être négatif')
    nm3_per_min = flow_l_min / 1000.0
    return nm3_per_min * 60.0 * params.hours_per_year * params.specific_energy_kwh_per_nm3


def annual_cost_eur(flow_l_min: float, params: CostParameters) -> float:
    """Coût annuel (€) d'une fuite."""
    return annual_energy_kwh(flow_l_min, params) * params.electricity_price_eur_per_kwh


def priority(cost_eur: float, params: CostParameters) -> str:
    """Priorité de réparation : 'haute', 'moyenne' ou 'basse'."""
    if cost_eur >= params.high_priority_eur:
        return 'haute'
    if cost_eur >= params.medium_priority_eur:
        return 'moyenne'
    return 'basse'
