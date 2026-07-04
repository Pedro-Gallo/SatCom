import math

import numpy as np

from communications.receiver import Receiver
from communications.satellite_link import PathLosses
from geometry.utils import EARTH_RADIUS
from models.ground_station import GroundStation
from models.orbit import KeplerianOrbit
from simulation import (
    Constellation,
    GroundNetwork,
    LinkBudgetConfig,
    SimulatedGroundStation,
    SimulatedSatellite,
    SimulationScenario,
    build_example_scenario,
    simulate_tracked_satellite_links,
)


def build_selection_scenario(stations):
    orbit = KeplerianOrbit(
        semi_major_axis=EARTH_RADIUS + 550e3,
        eccentricity=0.0,
        inclination=0.0,
        raan=0.0,
        argument_of_perigee=0.0,
        true_anomaly_at_epoch=0.0,
    )

    return SimulationScenario(
        constellation=Constellation(
            satellites=(
                SimulatedSatellite(
                    name="SAT-1",
                    orbit=orbit,
                ),
            )
        ),
        ground_network=GroundNetwork(stations=stations),
    )


def test_link_selection_chooses_closest_visible_station():
    scenario = build_selection_scenario(
        stations=(
            SimulatedGroundStation(
                name="Overhead",
                ground_station=GroundStation(
                    latitude=0.0,
                    longitude=0.0,
                ),
            ),
            SimulatedGroundStation(
                name="Near",
                ground_station=GroundStation(
                    latitude=0.0,
                    longitude=math.radians(5.0),
                ),
            ),
        )
    )

    samples = simulate_tracked_satellite_links(
        scenario=scenario,
        times=[0.0],
        tracked_satellite_name="SAT-1",
        minimum_elevation=0.0,
    )

    assert samples[0].visible
    assert samples[0].selected_station_name == "Overhead"


def test_link_selection_ignores_below_horizon_stations():
    scenario = build_selection_scenario(
        stations=(
            SimulatedGroundStation(
                name="Below",
                ground_station=GroundStation(
                    latitude=0.0,
                    longitude=math.pi,
                ),
            ),
        )
    )

    samples = simulate_tracked_satellite_links(
        scenario=scenario,
        times=[0.0],
        tracked_satellite_name="SAT-1",
        minimum_elevation=0.0,
    )

    assert not samples[0].visible
    assert samples[0].selected_station_name is None
    assert samples[0].distance_m is None
    assert samples[0].elevation_rad is None


def test_simulation_computes_cn_when_link_budget_is_configured():
    scenario = build_selection_scenario(
        stations=(
            SimulatedGroundStation(
                name="Overhead",
                ground_station=GroundStation(
                    latitude=0.0,
                    longitude=0.0,
                ),
            ),
        )
    )
    link_budget_config = LinkBudgetConfig(
        eirp_dbw=44.0,
        frequency_hz=12e9,
        bandwidth_hz=36e6,
        receiver=Receiver(
            antenna_gain_dbi=35.0,
            system_noise_temperature_k=500.0,
        ),
        path_losses=PathLosses(miscellaneous_loss_db=1.0),
    )

    samples = simulate_tracked_satellite_links(
        scenario=scenario,
        times=[0.0],
        tracked_satellite_name="SAT-1",
        minimum_elevation=0.0,
        link_budget_config=link_budget_config,
    )

    assert samples[0].cn_db is not None
    assert samples[0].link_budget_result is not None


def test_elevation_varies_over_time():
    scenario = build_example_scenario()
    tracked_satellite = scenario.constellation.get("SAT-1")
    samples = simulate_tracked_satellite_links(
        scenario=scenario,
        times=np.linspace(0, tracked_satellite.orbit.period, 40),
        tracked_satellite_name="SAT-1",
        minimum_elevation=-math.pi / 2,
    )
    elevations = [
        sample.elevation_rad
        for sample in samples
        if sample.elevation_rad is not None
    ]

    assert max(elevations) - min(elevations) > math.radians(1.0)
