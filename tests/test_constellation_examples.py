import numpy as np

from examples.animate_constellation_link import build_constellation_samples
from examples.animate_ground_station_tracking import (
    build_ground_station_tracking_samples,
)
from examples.animate_station_to_station_link import build_station_to_station_samples
from examples.plot_elliptical_orbit import build_elliptical_orbit


def test_constellation_example_builds_samples():
    samples = build_constellation_samples(
        frame_count=12,
        tracked_satellite_name="SAT-1",
    )

    assert len(samples) == 12
    assert all(sample.tracked_satellite_name == "SAT-1" for sample in samples)
    assert any(sample.cn_db is not None for sample in samples)


def test_constellation_example_keeps_link_visible_often():
    samples = build_constellation_samples(
        frame_count=160,
        tracked_satellite_name="SAT-1",
    )
    visible_count = sum(sample.visible for sample in samples)

    assert visible_count >= 90


def test_ground_station_tracking_example_builds_samples():
    samples = build_ground_station_tracking_samples(
        frame_count=12,
        tracked_station_name="Brasilia",
    )

    assert len(samples) == 12
    assert all(sample.tracked_station_name == "Brasilia" for sample in samples)
    assert any(sample.selected_satellite_name is not None for sample in samples)
    assert any(sample.azimuth_rad is not None for sample in samples)


def test_ground_station_tracking_example_uses_duration_minutes():
    samples = build_ground_station_tracking_samples(
        frame_count=5,
        tracked_station_name="Brasilia",
        duration_minutes=30,
    )

    assert samples[0].time == 0.0
    assert samples[-1].time == 30 * 60


def test_ground_station_tracking_example_keeps_link_visible():
    samples = build_ground_station_tracking_samples(
        frame_count=500,
        tracked_station_name="Brasilia",
    )

    assert all(sample.visible for sample in samples)


def test_station_to_station_example_builds_samples():
    samples = build_station_to_station_samples(
        frame_count=12,
        source_station_name="Brasilia",
        destination_station_name="Washington DC",
    )

    assert len(samples) == 12
    assert all(sample.source_station_name == "Brasilia" for sample in samples)
    assert all(
        sample.destination_station_name == "Washington DC"
        for sample in samples
    )
    assert any(sample.total_cn_db is not None for sample in samples)
    assert min(
        sample.total_cn_db
        for sample in samples
        if sample.total_cn_db is not None
    ) > 0


def test_station_to_station_example_uses_duration_minutes():
    samples = build_station_to_station_samples(
        frame_count=5,
        duration_minutes=45,
    )

    assert samples[0].time == 0.0
    assert samples[-1].time == 45 * 60


def test_station_to_station_example_keeps_link_visible():
    samples = build_station_to_station_samples(
        frame_count=500,
        source_station_name="Brasilia",
        destination_station_name="Washington DC",
    )

    assert all(sample.visible for sample in samples)


def test_station_to_station_example_accepts_interference_inputs():
    clear_samples = build_station_to_station_samples(frame_count=12)
    interfered_samples = build_station_to_station_samples(
        frame_count=12,
        uplink_interference_cn_db=18.0,
        downlink_interference_cn_db=20.0,
        intermodulation_cn_db=22.0,
    )

    assert min(sample.total_cn_db for sample in interfered_samples) < min(
        sample.total_cn_db for sample in clear_samples
    )
    assert (
        interfered_samples[0].satellite_link_result.uplink_interference_cn_db
        == 18.0
    )


def test_elliptical_orbit_example_uses_eccentricity():
    orbit = build_elliptical_orbit()
    perigee = orbit.radius_at_true_anomaly(0.0)
    apogee = orbit.radius_at_true_anomaly(np.pi)

    assert orbit.eccentricity > 0
    assert apogee > perigee
