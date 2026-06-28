import os
import sys
import numpy as np

# Look up one directory level to find the project root
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from models.ground_station import GroundStation
from geometry.utils import EARTH_RADIUS
from models.satellite import Satellite


def central_angle(sat, station):
    """
    Computes the central angle gamma between the satellite
    and the ground station.

    Returns:
        gamma in radians
    """

    cos_gamma = (
        np.cos(station.latitude)
        * np.cos(sat.latitude)
        * np.cos(sat.longitude - station.longitude)
        + np.sin(station.latitude)
        * np.sin(sat.latitude)
    )

    cos_gamma = np.clip(cos_gamma, -1.0, 1.0)

    return np.acos(cos_gamma)


def satellite_distance(sat, station):
    """
    Computes the distance between satellite and ground station.
    """

    gamma = central_angle(sat, station)

    re = EARTH_RADIUS
    rs = re + sat.altitude

    return rs * np.sqrt(
        1
        + (re / rs) ** 2
        - 2 * (re / rs) * np.cos(gamma)
    )


def elevation_angle(sat, station):
    """
    Computes satellite elevation angle seen from the station.

    Returns:
        elevation in radians
        (+90 = overhead, 0 = horizon, negative = below horizon)
    """

    gamma = central_angle(sat, station)

    re = EARTH_RADIUS
    rs = re + sat.altitude

    d = satellite_distance(sat, station)

    sin_elevation = (
        rs * np.cos(gamma) - re
    ) / d

    sin_elevation = np.clip(sin_elevation, -1.0, 1.0)

    return np.arcsin(sin_elevation)


def is_visible(sat, station, minimum_elevation=0.0):
    """
    Checks whether the satellite is visible from the station.

    Parameters:
        minimum_elevation: minimum elevation angle in radians
    """

    return elevation_angle(sat, station) >= minimum_elevation


def azimuth_angle(sat, station):
    """
    Computes satellite azimuth angle.

    Returns:
        azimuth in radians [0, 2*pi)
    """

    Le = station.latitude
    Ls = sat.latitude
    delta_lon = sat.longitude - station.longitude

    az = np.arctan2(
        np.sin(delta_lon) * np.cos(Ls),
        np.cos(Le) * np.sin(Ls)
        - np.sin(Le) * np.cos(Ls) * np.cos(delta_lon)
    )

    return az % (2 * np.pi)
