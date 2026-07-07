import math
from dataclasses import dataclass

import numpy as np

from geometry.utils import EARTH_RADIUS
from models.ground_station import GroundStation
from models.orbit import KeplerianOrbit

MAX_RANDOM_OBJECTS = 30
EXAMPLE_MEO_ALTITUDES_M = (10_000e3, 11_500e3, 13_000e3)
EXAMPLE_COVERAGE_ALTITUDE_M = 14_000e3
RANDOM_MEO_MIN_ALTITUDE_M = 8_000e3
RANDOM_MEO_MAX_ALTITUDE_M = 14_000e3


@dataclass(frozen=True)
class SimulatedSatellite:
    name: str
    orbit: KeplerianOrbit


@dataclass(frozen=True)
class SimulatedGroundStation:
    name: str
    ground_station: GroundStation


@dataclass(frozen=True)
class Constellation:
    satellites: tuple[SimulatedSatellite, ...]

    def __post_init__(self):
        _validate_named_items(self.satellites, "satellites")

    def get(self, name: str) -> SimulatedSatellite:
        for satellite in self.satellites:
            if satellite.name == name:
                return satellite

        raise ValueError(f"unknown satellite: {name}")


@dataclass(frozen=True)
class GroundNetwork:
    stations: tuple[SimulatedGroundStation, ...]

    def __post_init__(self):
        _validate_named_items(self.stations, "stations")


@dataclass(frozen=True)
class SimulationScenario:
    constellation: Constellation
    ground_network: GroundNetwork


def _validate_named_items(items, label):
    if not items:
        raise ValueError(f"{label} must not be empty")

    names = [item.name for item in items]
    if any(not name for name in names):
        raise ValueError(f"{label} must have non-empty names")

    if len(set(names)) != len(names):
        raise ValueError(f"{label} names must be unique")


def _validate_count(count: int):
    if not 1 <= count <= MAX_RANDOM_OBJECTS:
        raise ValueError(f"count must be between 1 and {MAX_RANDOM_OBJECTS}")


def _deg(value):
    return math.radians(value)


def build_example_constellation() -> Constellation:
    inclined_satellites = (
        SimulatedSatellite(
            name="SAT-1",
            orbit=KeplerianOrbit(
                semi_major_axis=EARTH_RADIUS + EXAMPLE_MEO_ALTITUDES_M[0],
                eccentricity=0.001,
                inclination=_deg(53.0),
                raan=_deg(25.0),
                argument_of_perigee=_deg(40.0),
                true_anomaly_at_epoch=_deg(0.0),
            ),
        ),
        SimulatedSatellite(
            name="SAT-2",
            orbit=KeplerianOrbit(
                semi_major_axis=EARTH_RADIUS + EXAMPLE_MEO_ALTITUDES_M[1],
                eccentricity=0.003,
                inclination=_deg(48.0),
                raan=_deg(145.0),
                argument_of_perigee=_deg(80.0),
                true_anomaly_at_epoch=_deg(120.0),
            ),
        ),
        SimulatedSatellite(
            name="SAT-3",
            orbit=KeplerianOrbit(
                semi_major_axis=EARTH_RADIUS + EXAMPLE_MEO_ALTITUDES_M[2],
                eccentricity=0.005,
                inclination=_deg(62.0),
                raan=_deg(260.0),
                argument_of_perigee=_deg(20.0),
                true_anomaly_at_epoch=_deg(240.0),
            ),
        ),
    )
    coverage_satellites = tuple(
        SimulatedSatellite(
            name=f"SAT-{index + 4}",
            orbit=KeplerianOrbit(
                semi_major_axis=EARTH_RADIUS + EXAMPLE_COVERAGE_ALTITUDE_M,
                eccentricity=0.001,
                inclination=0.0,
                raan=0.0,
                argument_of_perigee=0.0,
                true_anomaly_at_epoch=_deg(index * 45.0),
            ),
        )
        for index in range(8)
    )

    return Constellation(satellites=inclined_satellites + coverage_satellites)


def build_example_ground_network() -> GroundNetwork:
    stations = (
        SimulatedGroundStation(
            name="Cairo",
            ground_station=GroundStation(
                latitude=_deg(30.0),
                longitude=_deg(31.0),
            ),
        ),
        SimulatedGroundStation(
            name="Dubai",
            ground_station=GroundStation(
                latitude=_deg(25.2),
                longitude=_deg(55.3),
            ),
        ),
        SimulatedGroundStation(
            name="Almaty",
            ground_station=GroundStation(
                latitude=_deg(43.2),
                longitude=_deg(76.9),
            ),
        ),
        SimulatedGroundStation(
            name="Shanghai",
            ground_station=GroundStation(
                latitude=_deg(31.2),
                longitude=_deg(121.5),
            ),
        ),
        SimulatedGroundStation(
            name="Tokyo",
            ground_station=GroundStation(
                latitude=_deg(35.7),
                longitude=_deg(139.7),
            ),
        ),
        SimulatedGroundStation(
            name="Honolulu",
            ground_station=GroundStation(
                latitude=_deg(21.3),
                longitude=_deg(-157.8),
            ),
        ),
        SimulatedGroundStation(
            name="Tahiti",
            ground_station=GroundStation(
                latitude=_deg(-17.6),
                longitude=_deg(-149.6),
            ),
        ),
        SimulatedGroundStation(
            name="Santiago",
            ground_station=GroundStation(
                latitude=_deg(-33.4),
                longitude=_deg(-70.7),
            ),
        ),
        SimulatedGroundStation(
            name="Recife",
            ground_station=GroundStation(
                latitude=_deg(-8.1),
                longitude=_deg(-34.9),
            ),
        ),
        SimulatedGroundStation(
            name="Lisboa",
            ground_station=GroundStation(
                latitude=_deg(38.7),
                longitude=_deg(-9.1),
            ),
        ),
        SimulatedGroundStation(
            name="Brasilia",
            ground_station=GroundStation(
                latitude=_deg(-15.8),
                longitude=_deg(-47.9),
            ),
        ),
        SimulatedGroundStation(
            name="Washington DC",
            ground_station=GroundStation(
                latitude=_deg(38.9),
                longitude=_deg(-77.0),
            ),
        ),
    )

    return GroundNetwork(stations=stations)


def build_example_scenario() -> SimulationScenario:
    return SimulationScenario(
        constellation=build_example_constellation(),
        ground_network=build_example_ground_network(),
    )


def build_random_constellation(count: int, seed: int = 42) -> Constellation:
    _validate_count(count)
    rng = np.random.default_rng(seed)
    satellites = []

    for index in range(count):
        altitude_m = rng.uniform(
            RANDOM_MEO_MIN_ALTITUDE_M,
            RANDOM_MEO_MAX_ALTITUDE_M,
        )
        satellites.append(
            SimulatedSatellite(
                name=f"SAT-{index + 1}",
                orbit=KeplerianOrbit(
                    semi_major_axis=EARTH_RADIUS + altitude_m,
                    eccentricity=rng.uniform(0.0, 0.02),
                    inclination=rng.uniform(_deg(30.0), _deg(85.0)),
                    raan=rng.uniform(0.0, 2 * math.pi),
                    argument_of_perigee=rng.uniform(0.0, 2 * math.pi),
                    true_anomaly_at_epoch=rng.uniform(0.0, 2 * math.pi),
                ),
            )
        )

    return Constellation(satellites=tuple(satellites))


def build_random_ground_network(count: int, seed: int = 42) -> GroundNetwork:
    _validate_count(count)
    rng = np.random.default_rng(seed)
    stations = []

    for index in range(count):
        stations.append(
            SimulatedGroundStation(
                name=f"GS-{index + 1}",
                ground_station=GroundStation(
                    latitude=rng.uniform(_deg(-70.0), _deg(70.0)),
                    longitude=rng.uniform(-math.pi, math.pi),
                ),
            )
        )

    return GroundNetwork(stations=tuple(stations))
