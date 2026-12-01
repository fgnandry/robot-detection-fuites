"""Plan de balayage de la tourelle à un point d'inspection."""
from itertools import product
from typing import List, Sequence, Tuple


def scan_plan(pans: Sequence[float], tilts: Sequence[float]) -> List[Tuple[float, float]]:
    """Liste des positions (pan, tilt) à visiter, en serpentin.

    Le serpentin (gauche→droite puis droite→gauche à la ligne suivante) évite
    à la tourelle de revenir au début à chaque rangée : balayage plus rapide.
    """
    if not pans or not tilts:
        return []
    plan = []
    for i, tilt in enumerate(tilts):
        row = list(pans) if i % 2 == 0 else list(reversed(pans))
        plan.extend((pan, tilt) for pan in row)
    return plan


def full_grid(pans: Sequence[float], tilts: Sequence[float]) -> List[Tuple[float, float]]:
    """Toutes les combinaisons, sans ordre particulier (utile pour les tests)."""
    return list(product(pans, tilts))
