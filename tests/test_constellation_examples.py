import numpy as np

from examples.animate_constellation_link import build_constellation_samples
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


def test_elliptical_orbit_example_uses_eccentricity():
    orbit = build_elliptical_orbit()
    perigee = orbit.radius_at_true_anomaly(0.0)
    apogee = orbit.radius_at_true_anomaly(np.pi)

    assert orbit.eccentricity > 0
    assert apogee > perigee
