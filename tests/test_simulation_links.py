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
    SATELLITE_TO_BEST_STATION,
    STATION_TO_BEST_SATELLITE,
    STATION_TO_STATION_BEST_SATELLITE,
    SatelliteLinkBudgetConfig,
    SimulatedGroundStation,
    SimulatedSatellite,
    SimulationScenario,
    build_example_scenario,
    simulate_link_selection,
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


def equatorial_satellite(name, true_anomaly_deg, altitude_m=550e3):
    return SimulatedSatellite(
        name=name,
        orbit=KeplerianOrbit(
            semi_major_axis=EARTH_RADIUS + altitude_m,
            eccentricity=0.0,
            inclination=0.0,
            raan=0.0,
            argument_of_perigee=0.0,
            true_anomaly_at_epoch=math.radians(true_anomaly_deg),
        ),
    )


def build_multi_satellite_scenario(satellites, stations):
    return SimulationScenario(
        constellation=Constellation(satellites=tuple(satellites)),
        ground_network=GroundNetwork(stations=tuple(stations)),
    )


def default_one_way_link_budget():
    return LinkBudgetConfig(
        eirp_dbw=44.0,
        frequency_hz=12e9,
        bandwidth_hz=36e6,
        receiver=Receiver(
            antenna_gain_dbi=35.0,
            system_noise_temperature_k=500.0,
        ),
        path_losses=PathLosses(miscellaneous_loss_db=1.0),
    )


def default_satellite_link_budget():
    return SatelliteLinkBudgetConfig(
        uplink_eirp_dbw=44.0,
        downlink_eirp_dbw=44.0,
        uplink_frequency_hz=14e9,
        downlink_frequency_hz=12e9,
        bandwidth_hz=36e6,
        satellite_receiver=Receiver(
            antenna_gain_dbi=20.0,
            system_noise_temperature_k=500.0,
        ),
        ground_receiver=Receiver(
            antenna_gain_dbi=35.0,
            system_noise_temperature_k=500.0,
        ),
        uplink_losses=PathLosses(miscellaneous_loss_db=1.0),
        downlink_losses=PathLosses(miscellaneous_loss_db=1.0),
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
    assert np.isclose(samples[0].elevation_rad, math.pi / 2)
    assert samples[0].azimuth_rad is not None
    assert np.isclose(samples[0].subsatellite_latitude_rad, 0.0)
    assert np.isclose(samples[0].subsatellite_longitude_rad, 0.0)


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
    assert samples[0].azimuth_rad is None
    assert samples[0].subsatellite_latitude_rad is None
    assert samples[0].subsatellite_longitude_rad is None


def test_station_to_satellite_reports_eastward_azimuth():
    scenario = build_multi_satellite_scenario(
        satellites=(equatorial_satellite("EastSat", true_anomaly_deg=5.0),),
        stations=(
            SimulatedGroundStation(
                name="GS",
                ground_station=GroundStation(0.0, 0.0),
            ),
        ),
    )

    samples = simulate_link_selection(
        scenario=scenario,
        times=[0.0],
        minimum_elevation=0.0,
        selection_mode=STATION_TO_BEST_SATELLITE,
        tracked_station_name="GS",
    )

    assert samples[0].visible
    assert np.isclose(samples[0].azimuth_rad, math.radians(90.0))
    assert np.isclose(samples[0].subsatellite_latitude_rad, 0.0)
    assert np.isclose(
        samples[0].subsatellite_longitude_rad,
        math.radians(5.0),
    )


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
    link_budget_config = default_one_way_link_budget()

    samples = simulate_tracked_satellite_links(
        scenario=scenario,
        times=[0.0],
        tracked_satellite_name="SAT-1",
        minimum_elevation=0.0,
        link_budget_config=link_budget_config,
    )

    assert samples[0].cn_db is not None
    assert samples[0].link_budget_result is not None


def test_general_selection_satellite_to_best_station_uses_highest_cn():
    scenario = build_selection_scenario(
        stations=(
            SimulatedGroundStation(
                name="Near",
                ground_station=GroundStation(0.0, 0.0),
            ),
            SimulatedGroundStation(
                name="Far",
                ground_station=GroundStation(0.0, math.radians(8.0)),
            ),
        )
    )

    samples = simulate_link_selection(
        scenario=scenario,
        times=[0.0],
        minimum_elevation=0.0,
        selection_mode=SATELLITE_TO_BEST_STATION,
        tracked_satellite_name="SAT-1",
        link_budget_config=default_one_way_link_budget(),
    )

    assert samples[0].visible
    assert samples[0].selected_station_name == "Near"
    assert samples[0].selected_satellite_name == "SAT-1"
    assert samples[0].selection_mode == SATELLITE_TO_BEST_STATION


def test_general_selection_station_to_best_satellite_uses_highest_cn():
    scenario = build_multi_satellite_scenario(
        satellites=(
            equatorial_satellite("NearSat", true_anomaly_deg=0.0),
            equatorial_satellite("FarSat", true_anomaly_deg=8.0),
        ),
        stations=(
            SimulatedGroundStation(
                name="GS",
                ground_station=GroundStation(0.0, 0.0),
            ),
        ),
    )

    samples = simulate_link_selection(
        scenario=scenario,
        times=[0.0],
        minimum_elevation=0.0,
        selection_mode=STATION_TO_BEST_SATELLITE,
        tracked_station_name="GS",
        link_budget_config=default_one_way_link_budget(),
    )

    assert samples[0].visible
    assert samples[0].selected_satellite_name == "NearSat"
    assert samples[0].selected_station_name == "GS"
    assert samples[0].tracked_station_name == "GS"


def test_general_selection_station_to_best_satellite_falls_back_to_distance():
    scenario = build_multi_satellite_scenario(
        satellites=(
            equatorial_satellite("NearSat", true_anomaly_deg=0.0),
            equatorial_satellite("FarSat", true_anomaly_deg=8.0),
        ),
        stations=(
            SimulatedGroundStation(
                name="GS",
                ground_station=GroundStation(0.0, 0.0),
            ),
        ),
    )

    samples = simulate_link_selection(
        scenario=scenario,
        times=[0.0],
        minimum_elevation=0.0,
        selection_mode=STATION_TO_BEST_SATELLITE,
        tracked_station_name="GS",
    )

    assert samples[0].selected_satellite_name == "NearSat"
    assert samples[0].cn_db is None


def test_general_selection_station_to_station_ignores_satellites_not_visible_to_both():
    scenario = build_multi_satellite_scenario(
        satellites=(equatorial_satellite("SAT-1", true_anomaly_deg=0.0),),
        stations=(
            SimulatedGroundStation(
                name="Source",
                ground_station=GroundStation(0.0, 0.0),
            ),
            SimulatedGroundStation(
                name="Destination",
                ground_station=GroundStation(0.0, math.pi),
            ),
        ),
    )

    samples = simulate_link_selection(
        scenario=scenario,
        times=[0.0],
        minimum_elevation=0.0,
        selection_mode=STATION_TO_STATION_BEST_SATELLITE,
        source_station_name="Source",
        destination_station_name="Destination",
    )

    assert not samples[0].visible
    assert samples[0].selected_satellite_name is None
    assert samples[0].source_station_name == "Source"
    assert samples[0].destination_station_name == "Destination"


def test_general_selection_station_to_station_uses_highest_total_cn():
    scenario = build_multi_satellite_scenario(
        satellites=(
            equatorial_satellite("BestSat", true_anomaly_deg=5.0, altitude_m=900e3),
            equatorial_satellite("WorseSat", true_anomaly_deg=25.0, altitude_m=1500e3),
        ),
        stations=(
            SimulatedGroundStation(
                name="Source",
                ground_station=GroundStation(0.0, 0.0),
            ),
            SimulatedGroundStation(
                name="Destination",
                ground_station=GroundStation(0.0, math.radians(10.0)),
            ),
        ),
    )

    samples = simulate_link_selection(
        scenario=scenario,
        times=[0.0],
        minimum_elevation=math.radians(-20.0),
        selection_mode=STATION_TO_STATION_BEST_SATELLITE,
        source_station_name="Source",
        destination_station_name="Destination",
        satellite_link_budget_config=default_satellite_link_budget(),
    )

    assert samples[0].visible
    assert samples[0].selected_satellite_name == "BestSat"
    assert samples[0].total_cn_db is not None
    assert samples[0].satellite_link_result is not None
    assert samples[0].azimuth_rad is not None
    assert samples[0].destination_azimuth_rad is not None
    assert samples[0].subsatellite_latitude_rad is not None
    assert samples[0].subsatellite_longitude_rad is not None


def test_general_selection_station_to_station_applies_interference_terms():
    scenario = build_multi_satellite_scenario(
        satellites=(equatorial_satellite("SAT-1", true_anomaly_deg=5.0),),
        stations=(
            SimulatedGroundStation(
                name="Source",
                ground_station=GroundStation(0.0, 0.0),
            ),
            SimulatedGroundStation(
                name="Destination",
                ground_station=GroundStation(0.0, math.radians(10.0)),
            ),
        ),
    )
    clear_config = default_satellite_link_budget()
    interfered_config = SatelliteLinkBudgetConfig(
        uplink_eirp_dbw=clear_config.uplink_eirp_dbw,
        downlink_eirp_dbw=clear_config.downlink_eirp_dbw,
        uplink_frequency_hz=clear_config.uplink_frequency_hz,
        downlink_frequency_hz=clear_config.downlink_frequency_hz,
        bandwidth_hz=clear_config.bandwidth_hz,
        satellite_receiver=clear_config.satellite_receiver,
        ground_receiver=clear_config.ground_receiver,
        uplink_losses=clear_config.uplink_losses,
        downlink_losses=clear_config.downlink_losses,
        uplink_interference_cn_db=20.0,
        downlink_interference_cn_db=22.0,
        intermodulation_cn_db=24.0,
    )

    clear_sample = simulate_link_selection(
        scenario=scenario,
        times=[0.0],
        minimum_elevation=math.radians(-20.0),
        selection_mode=STATION_TO_STATION_BEST_SATELLITE,
        source_station_name="Source",
        destination_station_name="Destination",
        satellite_link_budget_config=clear_config,
    )[0]
    interfered_sample = simulate_link_selection(
        scenario=scenario,
        times=[0.0],
        minimum_elevation=math.radians(-20.0),
        selection_mode=STATION_TO_STATION_BEST_SATELLITE,
        source_station_name="Source",
        destination_station_name="Destination",
        satellite_link_budget_config=interfered_config,
    )[0]

    assert interfered_sample.total_cn_db < clear_sample.total_cn_db
    assert interfered_sample.satellite_link_result.uplink_interference_cn_db == 20.0
    assert interfered_sample.satellite_link_result.downlink_interference_cn_db == 22.0
    assert interfered_sample.satellite_link_result.intermodulation_cn_db == 24.0


def test_general_selection_station_to_station_falls_back_to_distance_sum():
    scenario = build_multi_satellite_scenario(
        satellites=(
            equatorial_satellite("BestGeometry", true_anomaly_deg=5.0, altitude_m=900e3),
            equatorial_satellite("WorseGeometry", true_anomaly_deg=25.0, altitude_m=1500e3),
        ),
        stations=(
            SimulatedGroundStation(
                name="Source",
                ground_station=GroundStation(0.0, 0.0),
            ),
            SimulatedGroundStation(
                name="Destination",
                ground_station=GroundStation(0.0, math.radians(10.0)),
            ),
        ),
    )

    samples = simulate_link_selection(
        scenario=scenario,
        times=[0.0],
        minimum_elevation=math.radians(-20.0),
        selection_mode=STATION_TO_STATION_BEST_SATELLITE,
        source_station_name="Source",
        destination_station_name="Destination",
    )

    assert samples[0].selected_satellite_name == "BestGeometry"
    assert samples[0].total_cn_db is None


def test_tracked_satellite_wrapper_preserves_selection_behavior():
    scenario = build_selection_scenario(
        stations=(
            SimulatedGroundStation(
                name="Overhead",
                ground_station=GroundStation(0.0, 0.0),
            ),
        )
    )

    wrapper_samples = simulate_tracked_satellite_links(
        scenario=scenario,
        times=[0.0],
        tracked_satellite_name="SAT-1",
        minimum_elevation=0.0,
    )
    general_samples = simulate_link_selection(
        scenario=scenario,
        times=[0.0],
        minimum_elevation=0.0,
        selection_mode=SATELLITE_TO_BEST_STATION,
        tracked_satellite_name="SAT-1",
    )

    assert wrapper_samples[0].selected_station_name == (
        general_samples[0].selected_station_name
    )
    assert wrapper_samples[0].distance_m == general_samples[0].distance_m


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
