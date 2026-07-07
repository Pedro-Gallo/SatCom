import math

import pytest

from communications.radio_math import parabolic_antenna_gain_dbi
from geometry.utils import EARTH_RADIUS
from ui.strings import PT_BR, REQUIRED_KEYS
from ui.tkinter_app import (
    ANTENNA_GAIN_PARABOLIC,
    AntennaGainInput,
    EirpInput,
    UiConfig,
    UiGroundStationInput,
    UiSatelliteInput,
    _build_one_way_link_budget_config,
    _build_satellite_link_budget_config,
    build_ui_samples,
    build_ui_scenario,
    calculate_eirp_dbw,
    remove_custom_item,
    replace_custom_item,
    resolve_receiver_gain_dbi,
    scenario_object_names,
    summarize_samples,
)
from simulation import (
    STATION_TO_BEST_SATELLITE,
    STATION_TO_STATION_BEST_SATELLITE,
)


def test_ui_strings_include_required_keys():
    for key in REQUIRED_KEYS:
        assert key in PT_BR
        assert PT_BR[key]


def test_ui_builds_fixed_scenario_samples():
    config = UiConfig(frame_count=40)
    scenario, samples = build_ui_samples(config)

    assert len(scenario.constellation.satellites) == 11
    assert len(samples) == 40
    assert any(sample.visible for sample in samples)
    assert any(sample.cn_db is not None for sample in samples)


def test_ui_builds_samples_with_duration_minutes():
    _, samples = build_ui_samples(
        UiConfig(
            frame_count=5,
            simulation_duration_min=30,
        )
    )

    assert samples[0].time == 0.0
    assert samples[-1].time == 30 * 60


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

    assert len(scenario.constellation.satellites) == 11
    assert len(scenario.ground_network.stations) == 12


def test_ui_lists_fixed_scenario_object_names():
    scenario = build_ui_scenario(UiConfig(mode="fixed"))
    satellite_names, station_names = scenario_object_names(scenario)

    assert satellite_names[:3] == ("SAT-1", "SAT-2", "SAT-3")
    assert len(satellite_names) == 11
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


def test_ui_builds_station_to_best_satellite_samples():
    _, samples = build_ui_samples(
        UiConfig(
            selection_mode=STATION_TO_BEST_SATELLITE,
            tracked_station_name="Brasilia",
            frame_count=12,
        )
    )

    assert len(samples) == 12
    assert all(sample.selection_mode == STATION_TO_BEST_SATELLITE for sample in samples)


def test_ui_builds_station_to_station_samples():
    _, samples = build_ui_samples(
        UiConfig(
            selection_mode=STATION_TO_STATION_BEST_SATELLITE,
            source_station_name="Brasilia",
            destination_station_name="Washington DC",
            frame_count=12,
        )
    )

    assert len(samples) == 12
    assert all(
        sample.selection_mode == STATION_TO_STATION_BEST_SATELLITE
        for sample in samples
    )


def test_ui_builds_one_way_link_budget_config():
    config = _build_one_way_link_budget_config(
        UiConfig(
            eirp_dbw=45,
            frequency_ghz=11,
            bandwidth_mhz=20,
            rx_gain_dbi=33,
            noise_temperature_k=450,
            losses_db=2,
        )
    )

    assert config.eirp_dbw == 45
    assert config.frequency_hz == 11e9
    assert config.bandwidth_hz == 20e6
    assert config.receiver.antenna_gain_dbi == 33
    assert config.receiver.system_noise_temperature_k == 450
    assert config.path_losses.miscellaneous_loss_db == 2


def test_ui_resolves_direct_receiver_gain():
    gain = resolve_receiver_gain_dbi(
        AntennaGainInput(
            method="direct",
            gain_dbi=33,
            diameter_m=1.2,
            efficiency=0.6,
        ),
        frequency_hz=12e9,
    )

    assert gain == 33


def test_ui_resolves_parabolic_receiver_gain():
    gain = resolve_receiver_gain_dbi(
        AntennaGainInput(
            method=ANTENNA_GAIN_PARABOLIC,
            gain_dbi=0,
            diameter_m=1.4,
            efficiency=0.55,
        ),
        frequency_hz=12e9,
    )

    expected = parabolic_antenna_gain_dbi(
        diameter_m=1.4,
        efficiency=0.55,
        frequency_hz=12e9,
    )
    assert gain == pytest.approx(expected)


def test_ui_resolves_portuguese_parabolic_receiver_gain_method():
    gain = resolve_receiver_gain_dbi(
        AntennaGainInput(
            method=PT_BR["gain_method_parabolic"],
            gain_dbi=0,
            diameter_m=1.0,
            efficiency=0.6,
        ),
        frequency_hz=12e9,
    )

    expected = parabolic_antenna_gain_dbi(
        diameter_m=1.0,
        efficiency=0.6,
        frequency_hz=12e9,
    )
    assert gain == pytest.approx(expected)


def test_ui_rejects_invalid_parabolic_receiver_gain_inputs():
    with pytest.raises(ValueError, match="diameter"):
        resolve_receiver_gain_dbi(
            AntennaGainInput(
                method=ANTENNA_GAIN_PARABOLIC,
                gain_dbi=0,
                diameter_m=0,
                efficiency=0.6,
            ),
            frequency_hz=12e9,
        )

    with pytest.raises(ValueError, match="efficiency"):
        resolve_receiver_gain_dbi(
            AntennaGainInput(
                method=ANTENNA_GAIN_PARABOLIC,
                gain_dbi=0,
                diameter_m=1,
                efficiency=1.2,
            ),
            frequency_hz=12e9,
        )

    with pytest.raises(ValueError, match="frequency"):
        resolve_receiver_gain_dbi(
            AntennaGainInput(
                method=ANTENNA_GAIN_PARABOLIC,
                gain_dbi=0,
                diameter_m=1,
                efficiency=0.6,
            ),
            frequency_hz=0,
        )


def test_ui_calculates_eirp_with_direct_gain():
    eirp = calculate_eirp_dbw(
        EirpInput(
            transmit_power_dbw=20,
            antenna=AntennaGainInput(
                method="direct",
                gain_dbi=35,
                diameter_m=1.2,
                efficiency=0.6,
            ),
            frequency_hz=12e9,
            losses_db=2,
        )
    )

    assert eirp == 53


def test_ui_calculates_eirp_with_parabolic_gain():
    eirp = calculate_eirp_dbw(
        EirpInput(
            transmit_power_dbw=20,
            antenna=AntennaGainInput(
                method=ANTENNA_GAIN_PARABOLIC,
                gain_dbi=0,
                diameter_m=1.2,
                efficiency=0.6,
            ),
            frequency_hz=12e9,
            losses_db=2,
        )
    )

    expected = 20 + parabolic_antenna_gain_dbi(
        diameter_m=1.2,
        efficiency=0.6,
        frequency_hz=12e9,
    ) - 2
    assert eirp == pytest.approx(expected)


def test_ui_rejects_negative_eirp_losses():
    with pytest.raises(ValueError, match="losses"):
        calculate_eirp_dbw(
            EirpInput(
                transmit_power_dbw=20,
                antenna=AntennaGainInput(method="direct", gain_dbi=35),
                frequency_hz=12e9,
                losses_db=-1,
            )
        )


def test_ui_builds_one_way_link_budget_config_with_parabolic_gain():
    config = _build_one_way_link_budget_config(
        UiConfig(
            frequency_ghz=12,
            rx_gain_method=ANTENNA_GAIN_PARABOLIC,
            rx_gain_dbi=0,
            rx_antenna_diameter_m=1.2,
            rx_antenna_efficiency=0.6,
        )
    )

    expected = parabolic_antenna_gain_dbi(
        diameter_m=1.2,
        efficiency=0.6,
        frequency_hz=12e9,
    )
    assert config.receiver.antenna_gain_dbi == pytest.approx(expected)


def test_ui_builds_satellite_link_budget_config():
    config = _build_satellite_link_budget_config(
        UiConfig(
            uplink_eirp_dbw=50,
            downlink_eirp_dbw=40,
            uplink_frequency_ghz=14,
            downlink_frequency_ghz=12,
            bandwidth_mhz=36,
            satellite_rx_gain_dbi=22,
            satellite_noise_temperature_k=600,
            satellite_losses_db=1.5,
            destination_rx_gain_dbi=35,
            destination_noise_temperature_k=500,
            destination_losses_db=2.5,
            uplink_interference_cn_db=28,
            downlink_interference_cn_db=30,
            intermodulation_cn_db=26,
        )
    )

    assert config.uplink_eirp_dbw == 50
    assert config.downlink_eirp_dbw == 40
    assert config.uplink_frequency_hz == 14e9
    assert config.downlink_frequency_hz == 12e9
    assert config.bandwidth_hz == 36e6
    assert config.satellite_receiver.antenna_gain_dbi == 22
    assert config.satellite_receiver.losses_db == 1.5
    assert config.ground_receiver.antenna_gain_dbi == 35
    assert config.ground_receiver.losses_db == 2.5
    assert config.uplink_interference_cn_db == 28
    assert config.downlink_interference_cn_db == 30
    assert config.intermodulation_cn_db == 26


def test_ui_builds_satellite_link_budget_config_with_parabolic_gains():
    config = _build_satellite_link_budget_config(
        UiConfig(
            uplink_frequency_ghz=14,
            downlink_frequency_ghz=12,
            satellite_rx_gain_method=ANTENNA_GAIN_PARABOLIC,
            satellite_rx_gain_dbi=0,
            satellite_rx_antenna_diameter_m=0.8,
            satellite_rx_antenna_efficiency=0.55,
            destination_rx_gain_method=ANTENNA_GAIN_PARABOLIC,
            destination_rx_gain_dbi=0,
            destination_rx_antenna_diameter_m=1.2,
            destination_rx_antenna_efficiency=0.6,
        )
    )

    expected_satellite_gain = parabolic_antenna_gain_dbi(
        diameter_m=0.8,
        efficiency=0.55,
        frequency_hz=14e9,
    )
    expected_destination_gain = parabolic_antenna_gain_dbi(
        diameter_m=1.2,
        efficiency=0.6,
        frequency_hz=12e9,
    )
    assert config.satellite_receiver.antenna_gain_dbi == pytest.approx(
        expected_satellite_gain
    )
    assert config.ground_receiver.antenna_gain_dbi == pytest.approx(
        expected_destination_gain
    )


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
