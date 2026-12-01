"""Logique de détection, sans ROS : filtrage, géométrie et dédoublonnage.

Une caméra acoustique donne une DIRECTION (azimut, élévation) et parfois une
distance. On en déduit un point 3D dans le repère de la caméra, que le nœud
ROS convertit ensuite dans le repère de la carte (map).
"""
import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

Point = Tuple[float, float, float]


@dataclass(frozen=True)
class FilterParameters:
    min_confidence: float = 0.6
    min_frequency_khz: float = 25.0   # les fuites sifflent surtout entre 25 et 80 kHz
    max_frequency_khz: float = 80.0
    min_level_db: float = 0.0


def is_plausible_leak(confidence: float, frequency_khz: float, level_db: float,
                      params: FilterParameters) -> Tuple[bool, str]:
    """Premier tri des détections brutes. Renvoie (accepté, raison du rejet)."""
    if confidence < params.min_confidence:
        return False, f'confiance trop faible ({confidence:.2f})'
    if not params.min_frequency_khz <= frequency_khz <= params.max_frequency_khz:
        return False, f'fréquence hors bande ({frequency_khz:.1f} kHz)'
    if level_db < params.min_level_db:
        return False, f'niveau trop faible ({level_db:.1f} dB)'
    return True, ''


def direction_to_point(azimuth_rad: float, elevation_rad: float, distance_m: float) -> Point:
    """Point 3D dans le repère caméra (x devant, y à gauche, z en haut)."""
    horizontal = distance_m * math.cos(elevation_rad)
    return (horizontal * math.cos(azimuth_rad),
            horizontal * math.sin(azimuth_rad),
            distance_m * math.sin(elevation_rad))


def distance(a: Point, b: Point) -> float:
    return math.dist(a, b)


@dataclass
class TrackedLeak:
    id: str
    inspection_point: str
    position: Point
    flow_l_min: float
    confidence: float
    image_path: str = ''
    times_seen: int = 1
    _sum: List[float] = field(default_factory=list, repr=False)


class LeakTracker:
    """Regroupe les détections proches en une seule fuite.

    Le même sifflement est vu depuis plusieurs angles de la tourelle et à
    chaque ronde : sans dédoublonnage, une fuite apparaîtrait dix fois.
    La position retenue est la moyenne des détections.
    """

    def __init__(self, merge_radius_m: float = 0.5, id_prefix: str = 'L-'):
        if merge_radius_m <= 0:
            raise ValueError('merge_radius_m doit être > 0')
        self.merge_radius_m = merge_radius_m
        self.id_prefix = id_prefix
        self.leaks: List[TrackedLeak] = []
        self._next = 1

    def seed(self, leak_id: str, inspection_point: str, position: Point, flow_l_min: float,
             confidence: float, times_seen: int = 1) -> None:
        """Recharge une fuite déjà connue (ex. depuis la base de données)."""
        self.leaks.append(TrackedLeak(leak_id, inspection_point, position, flow_l_min,
                                      confidence, times_seen=times_seen,
                                      _sum=[c * times_seen for c in position]))
        try:
            self._next = max(self._next, int(leak_id.removeprefix(self.id_prefix)) + 1)
        except ValueError:
            pass

    def nearest(self, position: Point) -> Optional[TrackedLeak]:
        best = min(self.leaks, key=lambda l: distance(l.position, position), default=None)
        if best is not None and distance(best.position, position) <= self.merge_radius_m:
            return best
        return None

    def update(self, inspection_point: str, position: Point, flow_l_min: float,
               confidence: float, image_path: str = '') -> Tuple[TrackedLeak, bool]:
        """Ajoute une détection. Renvoie (fuite, True si c'est une nouvelle fuite)."""
        leak = self.nearest(position)
        if leak is None:
            leak = TrackedLeak(f'{self.id_prefix}{self._next:04d}', inspection_point,
                               position, flow_l_min, confidence, image_path,
                               _sum=list(position))
            self._next += 1
            self.leaks.append(leak)
            return leak, True

        leak.times_seen += 1
        leak._sum = [s + c for s, c in zip(leak._sum, position)]
        leak.position = tuple(s / leak.times_seen for s in leak._sum)
        # On garde la meilleure mesure (la plus fiable) pour le débit et l'image.
        if confidence >= leak.confidence:
            leak.confidence = confidence
            leak.flow_l_min = flow_l_min
            if image_path:
                leak.image_path = image_path
        return leak, False
