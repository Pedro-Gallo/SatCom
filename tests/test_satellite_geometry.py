import os
import sys
import numpy as np

# Look up one directory level to find the project root
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from models.satellite import Satellite
from models.ground_station import GroundStation

from geometry.satellite_geometry import (
    central_angle,
    satellite_distance,
    elevation_angle,
    is_visible,
    azimuth_angle,
)


def deg(value):
    """Degrees to radians helper."""
    return np.deg2rad(value)


def test_geo_satellite_creation():
    sat = Satellite.create_geo(
        longitude=deg(20)
    )

    assert sat.latitude == 0
    assert sat.is_geo
    assert not sat.is_leo
    assert sat.orbit_type == "GEO"

    assert np.isclose(
        sat.altitude,
        35786e3,
        rtol=0.01
    )


def test_leo_satellite_creation():
    sat = Satellite.create_leo(
        latitude=deg(-15),
        longitude=deg(-47),
        altitude=500e3
    )

    assert sat.is_leo
    assert not sat.is_geo
    assert sat.orbit_type == "LEO"
    assert np.isclose(sat.latitude, deg(-15))
    assert np.isclose(sat.longitude, deg(-47))
    assert np.isclose(sat.altitude, 500e3)


def test_ground_station_validates_coordinate_ranges():
    GroundStation(
        latitude=deg(-90),
        longitude=deg(180)
    )

    with np.testing.assert_raises(ValueError):
        GroundStation(
            latitude=deg(91),
            longitude=deg(0)
        )

    with np.testing.assert_raises(ValueError):
        GroundStation(
            latitude=deg(0),
            longitude=deg(181)
        )


def test_satellite_validates_coordinate_and_altitude_ranges():
    Satellite(
        latitude=deg(0),
        longitude=deg(0),
        altitude=500e3
    )

    with np.testing.assert_raises(ValueError):
        Satellite(
            latitude=deg(0),
            longitude=deg(0),
            altitude=-1
        )

    with np.testing.assert_raises(ValueError):
        Satellite.create_geo(
            longitude=deg(181)
        )


def test_leo_satellite_validates_altitude_range():
    with np.testing.assert_raises(ValueError):
        Satellite.create_leo(
            latitude=deg(0),
            longitude=deg(0),
            altitude=100e3
        )

    with np.testing.assert_raises(ValueError):
        Satellite.create_leo(
            latitude=deg(0),
            longitude=deg(0),
            altitude=2500e3
        )


def test_northeast_satellite():

    station = GroundStation(
        latitude=deg(0),
        longitude=deg(0)
    )

    sat = Satellite(
        latitude=deg(10),
        longitude=deg(10),
        altitude=500e3
    )

    az = azimuth_angle(
        sat,
        station
    )

    # Satellite should be approximately northeast
    assert np.isclose(
        az,
        deg(45),
        atol=deg(5)
    )


def test_satellite_directly_above_station():

    station = GroundStation(
        latitude=deg(0),
        longitude=deg(0)
    )

    sat = Satellite.create_geo(
        longitude=deg(0)
    )

    elevation = elevation_angle(
        sat,
        station
    )

    azimuth = azimuth_angle(
        sat,
        station
    )

    assert np.isclose(
        elevation,
        deg(90),
        atol=deg(0.1)
    )


def test_leo_satellite_directly_above_station():
    station = GroundStation(
        latitude=deg(-15.8),
        longitude=deg(-47.9)
    )

    sat = Satellite.create_leo(
        latitude=deg(-15.8),
        longitude=deg(-47.9),
        altitude=500e3
    )

    assert np.isclose(
        satellite_distance(sat, station),
        500e3,
        atol=1e-6
    )
    assert np.isclose(
        elevation_angle(sat, station),
        deg(90),
        atol=1e-6
    )
    assert is_visible(sat, station)


def test_leo_satellite_below_horizon_when_far_away():
    station = GroundStation(
        latitude=deg(0),
        longitude=deg(0)
    )

    sat = Satellite.create_leo(
        latitude=deg(0),
        longitude=deg(90),
        altitude=500e3
    )

    assert elevation_angle(sat, station) < 0
    assert not is_visible(sat, station)


def test_washington_geo_link():
    """
    Washington DC receiving from GEO satellite at 134W.
    """

    station = GroundStation(
        latitude=deg(38.8),
        longitude=deg(-77)
    )

    satellite = Satellite.create_geo(
        longitude=deg(-134)
    )

    gamma = central_angle(
        satellite,
        station
    )

    distance = satellite_distance(
        satellite,
        station
    )

    elevation = elevation_angle(
        satellite,
        station
    )

    azimuth = azimuth_angle(
        satellite,
        station
    )

    # Sanity check for central angle
    assert 0 < gamma < np.pi

    # Approximate values
    expected_elevation = deg(16.8)
    expected_azimuth = deg(248)

    assert np.isclose(
        elevation,
        expected_elevation,
        atol=deg(1)
    )

    assert np.isclose(
        azimuth,
        expected_azimuth,
        atol=deg(2)
    )

    # Satellite should be visible
    assert elevation > deg(5)

    assert is_visible(
        satellite,
        station,
        minimum_elevation=deg(5)
    )


def test_satellite_below_horizon():

    station = GroundStation(
        latitude=deg(0),
        longitude=deg(0)
    )

    sat = Satellite.create_geo(
        longitude=deg(180)
    )

    elevation = elevation_angle(
        sat,
        station
    )

    assert elevation < 0

    assert not is_visible(
        sat,
        station
    )
