from ui.strings import PT_BR, REQUIRED_KEYS
from ui.tkinter_app import (
    UiConfig,
    build_ui_samples,
    build_ui_scenario,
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


def test_ui_default_seed_is_internal():
    config = UiConfig()

    assert config.seed == 42


def test_ui_sample_summary():
    _, samples = build_ui_samples(UiConfig(frame_count=40))
    summary = summarize_samples(samples)

    assert summary["total_count"] == 40
    assert summary["visible_count"] > 0
    assert summary["most_common_station"]


def test_tkinter_app_module_imports_without_opening_window():
    import ui.tkinter_app as tkinter_app

    assert tkinter_app.TkinterSimulationApp is not None
