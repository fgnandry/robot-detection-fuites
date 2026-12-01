import math

import pytest

from leak_detection.core import FilterParameters, LeakTracker, direction_to_point, is_plausible_leak


def test_filtre():
    p = FilterParameters(min_confidence=0.6, min_frequency_khz=25, max_frequency_khz=80)
    assert is_plausible_leak(0.9, 40, 30, p)[0]
    assert not is_plausible_leak(0.3, 40, 30, p)[0]
    assert not is_plausible_leak(0.9, 10, 30, p)[0]   # bruit audible de machine
    assert not is_plausible_leak(0.9, 95, 30, p)[0]


@pytest.mark.parametrize('az, el, expected', [
    (0, 0, (2, 0, 0)),                    # droit devant
    (math.pi / 2, 0, (0, 2, 0)),          # à gauche
    (0, math.pi / 2, (0, 0, 2)),          # au-dessus
])
def test_direction(az, el, expected):
    assert direction_to_point(az, el, 2) == pytest.approx(expected, abs=1e-9)


def test_dedoublonnage():
    t = LeakTracker(merge_radius_m=0.5)
    a, new_a = t.update('P1', (1, 1, 2), 30, 0.7)
    b, new_b = t.update('P1', (1.2, 1, 2), 40, 0.9, 'img.png')
    c, new_c = t.update('P1', (5, 5, 2), 10, 0.8)
    assert new_a and not new_b and new_c
    assert a is b and a.id == 'L-0001' and c.id == 'L-0002'
    assert a.times_seen == 2
    assert a.position == pytest.approx((1.1, 1, 2))
    assert a.flow_l_min == 40 and a.image_path == 'img.png'   # meilleure mesure gardée


def test_mesure_moins_fiable_ne_remplace_pas():
    t = LeakTracker()
    t.update('P1', (0, 0, 0), 40, 0.9)
    leak, _ = t.update('P1', (0.1, 0, 0), 5, 0.6)
    assert leak.flow_l_min == 40


def test_reprise_depuis_la_base():
    t = LeakTracker()
    t.seed('L-0007', 'P3', (2, 2, 2), 20, 0.8, times_seen=3)
    leak, new = t.update('P3', (2.1, 2, 2), 25, 0.9)
    assert not new and leak.id == 'L-0007' and leak.times_seen == 4
    other, _ = t.update('P3', (9, 9, 9), 5, 0.9)
    assert other.id == 'L-0008'
