from math import pi

import pytest

import common.geo as geo

BROOKLYN = (40.6782, -73.9442)
MANHATTAN = (40.7831, -73.9712)


def test_same_point_is_zero():
    assert geo.distance_miles(*BROOKLYN, *BROOKLYN) == 0


def test_distance_is_symmetric():
    there = geo.distance_miles(*BROOKLYN, *MANHATTAN)
    back = geo.distance_miles(*MANHATTAN, *BROOKLYN)
    assert there == pytest.approx(back)


def test_brooklyn_to_manhattan():
    assert geo.distance_miles(*BROOKLYN, *MANHATTAN) == pytest.approx(
        7.4, abs=0.1)


@pytest.mark.parametrize('point1, point2, fraction', [
    ((0, 0), (0, 90), 1 / 4),
    ((90, 0), (-90, 0), 1 / 2),
])
def test_fraction_of_earth(point1, point2, fraction):
    full_circle = 2 * pi * geo.EARTH_RADIUS_MILES
    assert geo.distance_miles(*point1, *point2) == pytest.approx(
        full_circle * fraction)
