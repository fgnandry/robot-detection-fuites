"""Lecture et vérification du fichier de mission (sans ROS)."""
import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import yaml


@dataclass
class Waypoint:
    name: str
    x: float
    y: float
    yaw: float = 0.0
    pan_angles_rad: List[float] = field(default_factory=list)   # vide = balayage par défaut
    tilt_angles_rad: List[float] = field(default_factory=list)


@dataclass
class Mission:
    points: List[Waypoint]
    dock: Optional[Waypoint] = None
    max_attempts: int = 2


class MissionError(ValueError):
    pass


def _waypoint(raw: dict, where: str) -> Waypoint:
    if not isinstance(raw, dict):
        raise MissionError(f'{where} : doit être un dictionnaire')
    for key in ('x', 'y'):
        if not isinstance(raw.get(key), (int, float)):
            raise MissionError(f'{where} : "{key}" manquant ou non numérique')
    return Waypoint(name=str(raw.get('name', where)), x=float(raw['x']), y=float(raw['y']),
                    yaw=float(raw.get('yaw', 0.0)),
                    pan_angles_rad=[float(a) for a in raw.get('pan_angles_rad', [])],
                    tilt_angles_rad=[float(a) for a in raw.get('tilt_angles_rad', [])])


def parse_mission(text: str) -> Mission:
    data = yaml.safe_load(text) or {}
    raw_points = data.get('points')
    if not raw_points:
        raise MissionError('la mission ne contient aucun point d\'inspection')
    points = [_waypoint(p, f'point {i + 1}') for i, p in enumerate(raw_points)]
    names = [p.name for p in points]
    duplicates = {n for n in names if names.count(n) > 1}
    if duplicates:
        raise MissionError(f'noms de points en double : {", ".join(sorted(duplicates))}')
    dock = _waypoint(dict(data['dock'], name='station'), 'station') if data.get('dock') else None
    attempts = int(data.get('max_attempts', 2))
    if attempts < 1:
        raise MissionError('max_attempts doit être ≥ 1')
    return Mission(points, dock, attempts)


def load_mission(path: str) -> Mission:
    with open(path, encoding='utf-8') as f:
        return parse_mission(f.read())


def yaw_to_quaternion(yaw: float) -> Tuple[float, float, float, float]:
    """Orientation (x, y, z, w) pour une rotation autour de l'axe vertical."""
    return 0.0, 0.0, math.sin(yaw / 2), math.cos(yaw / 2)
