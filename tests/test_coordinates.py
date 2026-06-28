import numpy as np

from geometry.coordinates import (
    ground_station_to_cartesian,
    satellite_to_cartesian,
    spherical_to_cartesian,
)
from geometry.utils import EARTH_RADIUS
from models.ground_station import GroundStation
from models.satellite import Satellite


def deg(value):
    return np.deg2rad(value)


def test_spherical_to_cartesian_equator_prime_meridian():
    position = spherical_to_cartesian(
        latitude=deg(0),
        longitude=deg(0),
        radius=EARTH_RADIUS
    )

    assert np.allclose(
        position,
        [EARTH_RADIUS, 0, 0],
        atol=1e-6
    )


def test_spherical_to_cartesian_equator_east_quarter():
    position = spherical_to_cartesian(
        latitude=deg(0),
        longitude=deg(90),
        radius=EARTH_RADIUS
    )

    assert np.allclose(
        position,
        [0, EARTH_RADIUS, 0],
        atol=1e-6
    )


def test_spherical_to_cartesian_north_pole():
    position = spherical_to_cartesian(
        latitude=deg(90),
        longitude=deg(45),
        radius=EARTH_RADIUS
    )

    assert np.allclose(
        position,
        [0, 0, EARTH_RADIUS],
        atol=1e-6
    )


def test_model_positions_to_cartesian():
    station = GroundStation(
        latitude=deg(0),
        longitude=deg(0)
    )
    satellite = Satellite.create_geo(
        longitude=deg(0)
    )

    assert np.isclose(
        np.linalg.norm(ground_station_to_cartesian(station)),
        EARTH_RADIUS
    )
    assert np.isclose(
        np.linalg.norm(satellite_to_cartesian(satellite)),
        EARTH_RADIUS + Satellite.GEO_ALTITUDE
    )
