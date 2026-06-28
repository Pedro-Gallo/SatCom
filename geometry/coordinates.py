import numpy as np

from geometry.utils import EARTH_RADIUS


def spherical_to_cartesian(latitude: float, longitude: float, radius: float):
    """
    Converts spherical latitude/longitude coordinates to Cartesian coordinates.

    Parameters:
        latitude: latitude in radians
        longitude: longitude in radians
        radius: distance from Earth's center in meters
    """

    x = radius * np.cos(latitude) * np.cos(longitude)
    y = radius * np.cos(latitude) * np.sin(longitude)
    z = radius * np.sin(latitude)

    return np.array([x, y, z])


def ground_station_to_cartesian(station):
    """
    Converts a ground station position to Earth-centered Cartesian coordinates.
    """

    return spherical_to_cartesian(
        latitude=station.latitude,
        longitude=station.longitude,
        radius=EARTH_RADIUS
    )


def satellite_to_cartesian(satellite):
    """
    Converts a satellite position to Earth-centered Cartesian coordinates.
    """

    return spherical_to_cartesian(
        latitude=satellite.latitude,
        longitude=satellite.longitude,
        radius=EARTH_RADIUS + satellite.altitude
    )
