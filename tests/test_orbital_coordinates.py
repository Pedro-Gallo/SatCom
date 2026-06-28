import numpy as np

from geometry.orbital_coordinates import (
    ecef_to_eci,
    eci_to_ecef,
    eci_to_pqw,
    pqw_to_eci,
    pqw_to_eci_matrix,
    rotation_matrix_x,
    rotation_matrix_z,
)


def deg(value):
    return np.deg2rad(value)


def test_rotation_matrix_z_rotates_x_to_y():
    result = rotation_matrix_z(deg(90)) @ np.array([1.0, 0.0, 0.0])

    assert np.allclose(
        result,
        [0.0, 1.0, 0.0],
        atol=1e-12
    )


def test_rotation_matrix_x_rotates_y_to_z():
    result = rotation_matrix_x(deg(90)) @ np.array([0.0, 1.0, 0.0])

    assert np.allclose(
        result,
        [0.0, 0.0, 1.0],
        atol=1e-12
    )


def test_pqw_to_eci_identity_when_orbital_angles_are_zero():
    vector_pqw = np.array([7000e3, 0.0, 0.0])

    result = pqw_to_eci(
        vector_pqw,
        raan=0.0,
        inclination=0.0,
        argument_of_perigee=0.0
    )

    assert np.allclose(
        result,
        vector_pqw
    )


def test_pqw_to_eci_applies_raan_rotation():
    result = pqw_to_eci(
        [1.0, 0.0, 0.0],
        raan=deg(90),
        inclination=0.0,
        argument_of_perigee=0.0
    )

    assert np.allclose(
        result,
        [0.0, 1.0, 0.0],
        atol=1e-12
    )


def test_pqw_to_eci_applies_inclination_rotation():
    result = pqw_to_eci(
        [0.0, 1.0, 0.0],
        raan=0.0,
        inclination=deg(90),
        argument_of_perigee=0.0
    )

    assert np.allclose(
        result,
        [0.0, 0.0, 1.0],
        atol=1e-12
    )


def test_pqw_to_eci_applies_argument_of_perigee_rotation():
    result = pqw_to_eci(
        [1.0, 0.0, 0.0],
        raan=0.0,
        inclination=0.0,
        argument_of_perigee=deg(90)
    )

    assert np.allclose(
        result,
        [0.0, 1.0, 0.0],
        atol=1e-12
    )


def test_pqw_to_eci_matrix_is_orthonormal():
    rotation = pqw_to_eci_matrix(
        raan=deg(40),
        inclination=deg(28),
        argument_of_perigee=deg(75)
    )

    assert np.allclose(
        rotation @ rotation.T,
        np.identity(3),
        atol=1e-12
    )


def test_pqw_to_eci_preserves_vector_norms_for_multiple_vectors():
    vectors_pqw = np.array([
        [7000e3, 0.0, 0.0],
        [0.0, 7.5e3, 0.0],
    ])

    vectors_eci = pqw_to_eci(
        vectors_pqw,
        raan=deg(40),
        inclination=deg(28),
        argument_of_perigee=deg(75)
    )

    assert np.allclose(
        np.linalg.norm(vectors_eci, axis=1),
        np.linalg.norm(vectors_pqw, axis=1)
    )


def test_eci_to_pqw_inverts_pqw_to_eci():
    vector_pqw = np.array([6800e3, 1200e3, 0.0])

    vector_eci = pqw_to_eci(
        vector_pqw,
        raan=deg(15),
        inclination=deg(55),
        argument_of_perigee=deg(130)
    )
    recovered_pqw = eci_to_pqw(
        vector_eci,
        raan=deg(15),
        inclination=deg(55),
        argument_of_perigee=deg(130)
    )

    assert np.allclose(
        recovered_pqw,
        vector_pqw
    )


def test_eci_to_ecef_identity_when_gsa_is_zero():
    vector_eci = np.array([1.0, 2.0, 3.0])

    result = eci_to_ecef(
        vector_eci,
        greenwich_sidereal_angle=0.0
    )

    assert np.allclose(
        result,
        vector_eci
    )


def test_eci_to_ecef_applies_negative_gsa_rotation():
    vector_eci = np.array([0.0, 1.0, 0.0])

    result = eci_to_ecef(
        vector_eci,
        greenwich_sidereal_angle=deg(90)
    )

    assert np.allclose(
        result,
        [1.0, 0.0, 0.0],
        atol=1e-12
    )


def test_ecef_to_eci_inverts_eci_to_ecef():
    vector_eci = np.array([4.0, -2.0, 7.0])

    vector_ecef = eci_to_ecef(
        vector_eci,
        greenwich_sidereal_angle=deg(35)
    )
    recovered_eci = ecef_to_eci(
        vector_ecef,
        greenwich_sidereal_angle=deg(35)
    )

    assert np.allclose(
        recovered_eci,
        vector_eci
    )


def test_eci_to_ecef_preserves_vector_norms_for_multiple_vectors():
    vectors_eci = np.array([
        [7000e3, 0.0, 0.0],
        [0.0, -1200e3, 5300e3],
    ])

    vectors_ecef = eci_to_ecef(
        vectors_eci,
        greenwich_sidereal_angle=deg(110)
    )

    assert np.allclose(
        np.linalg.norm(vectors_ecef, axis=1),
        np.linalg.norm(vectors_eci, axis=1)
    )
