import math
import pathlib

import pytest

from leak_mission.mission import MissionError, load_mission, parse_mission, yaw_to_quaternion


def test_mission_fournie_valide():
    m = load_mission(str(pathlib.Path(__file__).parents[1] / 'config' / 'mission_zone.yaml'))
    assert [p.name for p in m.points] == ['P1_compresseur', 'P2_nourrice_A', 'P3_ligne_3']
    assert m.dock.name == 'station'
    assert m.points[1].tilt_angles_rad == [0.0, 0.6, 1.0]


@pytest.mark.parametrize('text, message', [
    ('points: []', 'aucun point'),
    ('points: [{name: A, x: 1}]', '"y"'),
    ('points: [{name: A, x: 1, y: 1}, {name: A, x: 2, y: 2}]', 'double'),
    ('max_attempts: 0\npoints: [{x: 1, y: 1}]', 'max_attempts'),
])
def test_erreurs_de_mission(text, message):
    with pytest.raises(MissionError, match=message):
        parse_mission(text)


def test_quaternion():
    x, y, z, w = yaw_to_quaternion(math.pi / 2)
    assert (x, y) == (0, 0)
    assert z == pytest.approx(math.sqrt(2) / 2) and w == pytest.approx(math.sqrt(2) / 2)
