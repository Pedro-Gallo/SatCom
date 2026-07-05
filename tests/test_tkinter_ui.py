import math

import pytest

from geometry.utils import EARTH_RADIUS
from ui.strings import PT_BR, REQUIRED_KEYS
from ui.tkinter_app import (
    UiConfig,
    UiGroundStationInput,
    UiSatelliteInput,
    build_ui_samples,
    build_ui_scenario,
    remove_custom_item,
    replace_custom_item,
    scenario_object_names,
    summarize_samples,
)


def test_ui_strings_include_required_keys():
    for key in REQUIRED_KEYS:
        assert key in PT_BR
        assert PT_BR[key]


def test_ui_builds_fixed_scenario_samples():
    config = UiConfig(frame_count=40)
    scenario, samples = build_ui_samples(config)

    assert len(scenario.constellation.satellites) == 3
    assert len(samples) == 40
    assert any(sample.visible for sample in samples)
    assert any(sample.cn_db is not None for sample in samples)


def test_ui_builds_random_scenario():
    config = UiConfig(
        mode="random",
        satellite_count=4,
        station_count=5,
        frame_count=20,
        tracked_satellite_name="SAT-1",
    )
    scenario = build_ui_scenario(config)
    _, samples = build_ui_samples(config)

    assert len(scenario.constellation.satellites) == 4
    assert len(scenario.ground_network.stations) == 5
    assert len(samples) == 20


def test_ui_fixed_mode_ignores_random_counts():
    scenario = build_ui_scenario(
        UiConfig(
            mode="fixed",
            satellite_count=30,
            station_count=30,
        )
    )

    assert len(scenario.constellation.satellites) == 3
    assert len(scenario.ground_network.stations) == 12


def test_ui_lists_fixed_scenario_object_names():
    scenario = build_ui_scenario(UiConfig(mode="fixed"))
    satellite_names, station_names = scenario_object_names(scenario)

    assert satellite_names == ("SAT-1", "SAT-2", "SAT-3")
    assert "Brasilia" in station_names
    assert "Washington DC" in station_names


def test_ui_default_seed_is_internal():
    config = UiConfig()

    assert config.seed == 42


def test_ui_builds_custom_scenario():
    scenario = build_ui_scenario(
        UiConfig(
            mode="custom",
            custom_satellites=(
                UiSatelliteInput(
                    name="MANUAL-1",
                    altitude_km=800,
                    eccentricity=0.01,
                    inclination_deg=55,
                    raan_deg=25,
                    argument_of_perigee_deg=40,
                    true_anomaly_deg=15,
                ),
            ),
            custom_ground_stations=(
                UiGroundStationInput(
                    name="Brasilia",
                    latitude_deg=-15.8,
                    longitude_deg=-47.9,
                ),
            ),
        )
    )

    satellite = scenario.constellation.satellites[0]
    station = scenario.ground_network.stations[0]

    assert satellite.name == "MANUAL-1"
    assert satellite.orbit.semi_major_axis == pytest.approx(EARTH_RADIUS + 800e3)
    assert satellite.orbit.inclination == pytest.approx(math.radians(55))
    assert satellite.orbit.raan == pytest.approx(math.radians(25))
    assert station.name == "Brasilia"
    assert station.ground_station.latitude == pytest.approx(math.radians(-15.8))
    assert station.ground_station.longitude == pytest.approx(math.radians(-47.9))


def test_ui_custom_scenario_requires_satellites_and_stations():
    with pytest.raises(ValueError, match="satélite"):
        build_ui_scenario(
            UiConfig(
                mode="custom",
                custom_ground_stations=(
                    UiGroundStationInput("GS-1", latitude_deg=0, longitude_deg=0),
                ),
            )
        )

    with pytest.raises(ValueError, match="estação"):
        build_ui_scenario(
            UiConfig(
                mode="custom",
                custom_satellites=(
                    UiSatelliteInput(
                        "SAT-1",
                        altitude_km=700,
                        eccentricity=0,
                        inclination_deg=45,
                        raan_deg=0,
                        argument_of_perigee_deg=0,
                        true_anomaly_deg=0,
                    ),
                ),
            )
        )


def test_ui_custom_scenario_rejects_duplicate_names():
    with pytest.raises(ValueError, match="unique"):
        build_ui_scenario(
            UiConfig(
                mode="custom",
                custom_satellites=(
                    UiSatelliteInput("SAT-1", 700, 0, 45, 0, 0, 0),
                    UiSatelliteInput("SAT-1", 800, 0, 50, 0, 0, 0),
                ),
                custom_ground_stations=(
                    UiGroundStationInput("GS-1", 0, 0),
                ),
            )
        )


def test_ui_builds_custom_scenario_samples():
    _, samples = build_ui_samples(
        UiConfig(
            mode="custom",
            frame_count=12,
            tracked_satellite_name="MANUAL-1",
            custom_satellites=(
                UiSatelliteInput("MANUAL-1", 900, 0.001, 53, 25, 40, 0),
            ),
            custom_ground_stations=(
                UiGroundStationInput("Recife", -8.1, -34.9),
            ),
        )
    )

    assert len(samples) == 12
    assert all(sample.tracked_satellite_name == "MANUAL-1" for sample in samples)


def test_ui_replaces_custom_item():
    items = (
        UiSatelliteInput("SAT-1", 700, 0, 45, 0, 0, 0),
        UiSatelliteInput("SAT-2", 800, 0, 50, 0, 0, 0),
    )
    updated = UiSatelliteInput("SAT-2B", 900, 0.01, 55, 1, 2, 3)

    result = replace_custom_item(items, 1, updated)

    assert result == (items[0], updated)
    assert items[1].name == "SAT-2"


def test_ui_removes_custom_item():
    items = (
        UiGroundStationInput("GS-1", 0, 0),
        UiGroundStationInput("GS-2", 10, 20),
    )

    result = remove_custom_item(items, 0)

    assert result == (items[1],)
    assert len(items) == 2


def test_ui_sample_summary():
    _, samples = build_ui_samples(UiConfig(frame_count=40))
    summary = summarize_samples(samples)

    assert summary["total_count"] == 40
    assert summary["visible_count"] > 0
    assert summary["most_common_station"]


def test_tkinter_app_module_imports_without_opening_window():
    import ui.tkinter_app as tkinter_app

    assert tkinter_app.TkinterSimulationApp is not None
