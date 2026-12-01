"""Interface avec la caméra acoustique.

`AcousticCamera` définit ce que le reste du logiciel attend d'une caméra.
Pour le vrai matériel, il suffira d'écrire une classe qui en hérite et qui
utilise le SDK du fabricant (voir `VendorAcousticCamera`) : rien d'autre à
changer dans le projet.

`SimulatedAcousticCamera` permet de tout développer et tester sans caméra.
"""
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class RawDetection:
    azimuth_rad: float      # dans le repère caméra, + = à gauche
    elevation_rad: float    # + = vers le haut
    distance_m: float       # 0 = inconnue
    frequency_khz: float
    sound_level_db: float
    flow_l_min: float       # 0 = non estimé
    confidence: float
    image_path: str = ''


class AcousticCamera(ABC):
    @abstractmethod
    def capture(self, pan_rad: float, tilt_rad: float, inspection_point: str) -> List[RawDetection]:
        """Fait une mesure dans la position actuelle de la tourelle."""


def _wrap(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


class SimulatedAcousticCamera(AcousticCamera):
    """Caméra virtuelle : des fuites fictives sont placées à chaque point d'inspection.

    simulated_leaks = {
        'P1_compresseur': [{'pan': 0.3, 'tilt': 0.5, 'distance': 3.0, 'flow': 40.0}, ...],
    }
    pan/tilt = direction de la fuite vue depuis la base du robot (rad).
    """

    def __init__(self, simulated_leaks: Dict[str, List[dict]],
                 horizontal_fov_rad: float = 1.0, vertical_fov_rad: float = 0.8):
        self.leaks = simulated_leaks or {}
        self.h_fov = horizontal_fov_rad
        self.v_fov = vertical_fov_rad

    def capture(self, pan_rad, tilt_rad, inspection_point):
        found = []
        for leak in self.leaks.get(inspection_point, []):
            az = _wrap(leak['pan'] - pan_rad)
            el = leak['tilt'] - tilt_rad
            if abs(az) <= self.h_fov / 2 and abs(el) <= self.v_fov / 2:
                found.append(RawDetection(
                    azimuth_rad=az, elevation_rad=el,
                    distance_m=leak.get('distance', 0.0),
                    frequency_khz=leak.get('frequency_khz', 40.0),
                    sound_level_db=leak.get('level_db', 30.0),
                    flow_l_min=leak.get('flow', 0.0),
                    confidence=leak.get('confidence', 0.9)))
        return found


class VendorAcousticCamera(AcousticCamera):
    """À ÉCRIRE quand la caméra sera choisie : appel du SDK/API du fabricant.

    Étapes habituelles : connexion (USB/Ethernet), réglage de la bande de
    fréquence (ex. 25-80 kHz), déclenchement d'une mesure, lecture des sources
    détectées (direction, niveau, débit estimé), enregistrement de l'image.
    """

    def __init__(self, **settings):
        raise NotImplementedError('Pilote de la caméra acoustique réelle à développer')

    def capture(self, pan_rad, tilt_rad, inspection_point):
        raise NotImplementedError
