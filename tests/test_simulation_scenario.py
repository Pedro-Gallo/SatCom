import math

import numpy as np
import pytest

from simulation import (
    build_example_constellation,
    build_example_ground_network,
    build_example_scenario,
    build_random_constellation,
    build_random_ground_network,
)
from geometry.utils import EARTH_RADIUS


def test_example_scenario_counts():
    scenario = build_example_scenario()

    assert len(scenario.constellation.satellites) == 11
    assert len(scenario.ground_network.stations) == 12


def test_example_constellation_uses_meo_altitudes_for_visual_demo():
    constellation = build_example_constellation()
    altitudes = [
        satellite.orbit.semi_major_axis - EARTH_RADIUS
        for satellite in constellation.satellites
    ]

    assert min(altitudes) >= 8_000e3
    assert max(altitudes) <= 14_000e3


def test_random_constellation_is_deterministic():
    first = build_random_constellation(count=5, seed=7)
    second = build_random_constellation(count=5, seed=7)

    for first_satellite, second_satellite in zip(
        first.satellites,
        second.satellites,
    ):
        assert first_satellite.name == second_satellite.name
        assert np.isclose(
            first_satellite.orbit.semi_major_axis,
            second_satellite.orbit.semi_major_axis,
            atol=1e-12,
        )
        assert np.isclose(
            first_satellite.orbit.raan,
            second_satellite.orbit.raan,
            atol=1e-12,
        )


def test_random_constellation_uses_meo_altitude_range():
    constellation = build_random_constellation(count=10, seed=9)
    altitudes = [
        satellite.orbit.semi_major_axis - EARTH_RADIUS
        for satellite in constellation.satellites
    ]

    assert min(altitudes) >= 8_000e3
    assert max(altitudes) <= 14_000e3


def test_random_ground_network_is_deterministic():
    first = build_random_ground_network(count=5, seed=8)
    second = build_random_ground_network(count=5, seed=8)

    for first_station, second_station in zip(first.stations, second.stations):
        assert first_station.name == second_station.name
        assert np.isclose(
            first_station.ground_station.latitude,
            second_station.ground_station.latitude,
            atol=1e-12,
        )
        assert np.isclose(
            first_station.ground_station.longitude,
            second_station.ground_station.longitude,
            atol=1e-12,
        )


def test_random_builders_reject_invalid_counts():
    with pytest.raises(ValueError):
        build_random_constellation(count=0)

    with pytest.raises(ValueError):
        build_random_constellation(count=31)

    with pytest.raises(ValueError):
        build_random_ground_network(count=0)

    with pytest.raises(ValueError):
        build_random_ground_network(count=31)


def test_named_collections_reject_unknown_satellite():
    constellation = build_example_constellation()

    with pytest.raises(ValueError):
        constellation.get("missing")


def test_example_ground_network_names_are_unique():
    network = build_example_ground_network()
    names = [station.name for station in network.stations]

    assert len(names) == len(set(names))
    assert all(-math.pi / 2 <= station.ground_station.latitude <= math.pi / 2 for station in network.stations)
