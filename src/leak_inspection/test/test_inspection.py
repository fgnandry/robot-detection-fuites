import math

from leak_inspection.acoustic_camera import SimulatedAcousticCamera
from leak_inspection.scan import full_grid, scan_plan


def test_serpentin():
    assert scan_plan([1, 2, 3], [0, 1]) == [(1, 0), (2, 0), (3, 0), (3, 1), (2, 1), (1, 1)]
    assert sorted(scan_plan([1, 2], [5, 6])) == sorted(full_grid([1, 2], [5, 6]))
    assert scan_plan([], [0]) == []


def test_camera_simulee_champ_de_vision():
    cam = SimulatedAcousticCamera({'P1': [{'pan': 0.2, 'tilt': 0.5, 'distance': 2, 'flow': 60}]},
                                  horizontal_fov_rad=1.0, vertical_fov_rad=0.8)
    vue = cam.capture(0.0, 0.5, 'P1')
    assert len(vue) == 1
    assert math.isclose(vue[0].azimuth_rad, 0.2) and math.isclose(vue[0].elevation_rad, 0.0)
    assert cam.capture(1.5, 0.5, 'P1') == []      # hors champ horizontal
    assert cam.capture(0.0, -0.5, 'P1') == []     # hors champ vertical
    assert cam.capture(0.0, 0.5, 'P9') == []      # point sans fuite


def test_camera_simulee_angle_qui_fait_le_tour():
    cam = SimulatedAcousticCamera({'P': [{'pan': 3.1, 'tilt': 0}]})
    assert len(cam.capture(-3.1, 0, 'P')) == 1    # 3,1 et -3,1 rad sont voisins


def test_balayage_par_defaut_couvre_les_fuites_de_demo():
    import yaml, pathlib
    leaks = yaml.safe_load((pathlib.Path(__file__).parents[1] / 'config' / 'simulated_leaks.yaml').read_text())
    cam = SimulatedAcousticCamera(leaks)
    for point, items in leaks.items():
        seen = set()
        for pan, tilt in scan_plan([-1.5, -0.75, 0.0, 0.75, 1.5], [0.0, 0.6]):
            for d in cam.capture(pan, tilt, point):
                seen.add(round(pan + d.azimuth_rad, 3))
        assert len(seen) == len(items), point
