import numpy as np

from geometry.utils import EARTH_MU, EARTH_RADIUS
from models.orbit import KeplerianOrbit


def deg(value):
    return np.deg2rad(value)


def circular_leo_orbit():
    return KeplerianOrbit(
        semi_major_axis=EARTH_RADIUS + 500e3,
        eccentricity=0.0,
        inclination=deg(0),
        raan=deg(0),
        argument_of_perigee=deg(0),
    )


def test_orbit_validates_parameters():
    with np.testing.assert_raises(ValueError):
        KeplerianOrbit(
            semi_major_axis=-1,
            eccentricity=0.0,
            inclination=0.0,
            raan=0.0,
            argument_of_perigee=0.0,
        )

    with np.testing.assert_raises(ValueError):
        KeplerianOrbit(
            semi_major_axis=EARTH_RADIUS + 500e3,
            eccentricity=1.0,
            inclination=0.0,
            raan=0.0,
            argument_of_perigee=0.0,
        )


def test_circular_orbit_period_matches_kepler_third_law():
    orbit = circular_leo_orbit()
    expected_period = 2 * np.pi * np.sqrt(
        orbit.semi_major_axis ** 3 / EARTH_MU
    )

    assert np.isclose(
        orbit.period,
        expected_period
    )


def test_circular_orbit_position_velocity_pqw_at_epoch():
    orbit = circular_leo_orbit()

    position, velocity = orbit.position_velocity_pqw(
        true_anomaly=0.0
    )

    assert np.allclose(
        position,
        [orbit.semi_major_axis, 0.0, 0.0]
    )
    assert np.allclose(
        velocity,
        [0.0, np.sqrt(EARTH_MU / orbit.semi_major_axis), 0.0]
    )


def test_circular_orbit_advances_quarter_period():
    orbit = circular_leo_orbit()

    state = orbit.state_at_time(
        orbit.period / 4
    )

    assert np.isclose(
        state["true_anomaly"],
        deg(90)
    )
    assert np.allclose(
        state["position_eci"],
        [0.0, orbit.semi_major_axis, 0.0],
        atol=1e-6
    )


def test_elliptic_orbit_radius_at_perigee_and_apogee():
    orbit = KeplerianOrbit(
        semi_major_axis=10_000e3,
        eccentricity=0.2,
        inclination=deg(30),
        raan=deg(40),
        argument_of_perigee=deg(10),
    )

    assert np.isclose(
        orbit.radius_at_true_anomaly(0.0),
        orbit.semi_major_axis * (1 - orbit.eccentricity)
    )
    assert np.isclose(
        orbit.radius_at_true_anomaly(np.pi),
        orbit.semi_major_axis * (1 + orbit.eccentricity)
    )


def test_sample_returns_state_for_each_time():
    orbit = circular_leo_orbit()
    times = [0.0, 10.0, 20.0]

    states = orbit.sample(times)

    assert [state["time"] for state in states] == times
    assert all("position_eci" in state for state in states)
    assert all("velocity_eci" in state for state in states)
