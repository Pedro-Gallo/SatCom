import numpy as np


def rotation_matrix_x(angle: float):
    """
    Returns a right-handed rotation matrix about the x-axis.
    """

    cos_angle = np.cos(angle)
    sin_angle = np.sin(angle)

    return np.array([
        [1.0, 0.0, 0.0],
        [0.0, cos_angle, -sin_angle],
        [0.0, sin_angle, cos_angle],
    ])


def rotation_matrix_z(angle: float):
    """
    Returns a right-handed rotation matrix about the z-axis.
    """

    cos_angle = np.cos(angle)
    sin_angle = np.sin(angle)

    return np.array([
        [cos_angle, -sin_angle, 0.0],
        [sin_angle, cos_angle, 0.0],
        [0.0, 0.0, 1.0],
    ])


def pqw_to_eci_matrix(
    raan: float,
    inclination: float,
    argument_of_perigee: float,
):
    """
    Builds the PQW-to-ECI rotation matrix.

    Parameters:
        raan: RAAN angle in radians
        inclination: orbital inclination in radians
        argument_of_perigee: AOP angle in radians
    """

    return (
        rotation_matrix_z(raan)
        @ rotation_matrix_x(inclination)
        @ rotation_matrix_z(argument_of_perigee)
    )


def transform_vectors(rotation_matrix, vectors):
    """
    Applies a rotation matrix to one vector or to an array of row vectors.
    """

    vector_array = np.asarray(vectors, dtype=float)

    if vector_array.shape == (3,):
        return rotation_matrix @ vector_array

    if vector_array.ndim == 2 and vector_array.shape[1] == 3:
        return vector_array @ rotation_matrix.T

    raise ValueError("vectors must have shape (3,) or (n, 3)")


def pqw_to_eci(
    vectors_pqw,
    raan: float,
    inclination: float,
    argument_of_perigee: float,
):
    """
    Converts vector coordinates from PQW to ECI.
    """

    return transform_vectors(
        pqw_to_eci_matrix(
            raan=raan,
            inclination=inclination,
            argument_of_perigee=argument_of_perigee
        ),
        vectors_pqw
    )


def eci_to_pqw(
    vectors_eci,
    raan: float,
    inclination: float,
    argument_of_perigee: float,
):
    """
    Converts vector coordinates from ECI to PQW.
    """

    return transform_vectors(
        pqw_to_eci_matrix(
            raan=raan,
            inclination=inclination,
            argument_of_perigee=argument_of_perigee
        ).T,
        vectors_eci
    )


def eci_to_ecef(vectors_eci, greenwich_sidereal_angle: float):
    """
    Converts vector coordinates from ECI to ECEF.

    Parameters:
        greenwich_sidereal_angle: GSA in radians
    """

    return transform_vectors(
        rotation_matrix_z(-greenwich_sidereal_angle),
        vectors_eci
    )


def ecef_to_eci(vectors_ecef, greenwich_sidereal_angle: float):
    """
    Converts vector coordinates from ECEF to ECI.

    Parameters:
        greenwich_sidereal_angle: GSA in radians
    """

    return transform_vectors(
        rotation_matrix_z(greenwich_sidereal_angle),
        vectors_ecef
    )
