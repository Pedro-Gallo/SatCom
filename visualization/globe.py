import os

import numpy as np

from geometry.coordinates import (
    ground_station_to_cartesian,
    spherical_to_cartesian,
    satellite_to_cartesian,
)
from geometry.satellite_geometry import (
    azimuth_angle,
    elevation_angle,
    is_visible,
    satellite_distance,
)
from geometry.utils import EARTH_RADIUS


def _set_equal_axes(ax, limit):
    ax.set_xlim(-limit, limit)
    ax.set_ylim(-limit, limit)
    ax.set_zlim(-limit, limit)
    ax.set_box_aspect((1, 1, 1))


def _format_geometry_label(satellite, station):
    distance_km = satellite_distance(satellite, station) / 1000
    elevation_deg = np.rad2deg(elevation_angle(satellite, station))
    azimuth_deg = np.rad2deg(azimuth_angle(satellite, station))

    return (
        f"Distance: {distance_km:.1f} km\n"
        f"Elevation: {elevation_deg:.1f} deg\n"
        f"Azimuth: {azimuth_deg:.1f} deg"
    )


def plot_satellite_geometry(
    station,
    satellite,
    minimum_elevation=0.0,
    ax=None,
    show=True,
):
    """
    Plots Earth, a ground station, a satellite, and their line of sight.

    Parameters:
        station: GroundStation instance
        satellite: Satellite instance
        minimum_elevation: minimum visibility elevation in radians
        ax: optional matplotlib 3D axes
        show: whether to call matplotlib.pyplot.show()

    Returns:
        (figure, axes)
    """

    os.environ.setdefault("MPLCONFIGDIR", "/tmp/satcom-matplotlib")
    os.makedirs(os.environ["MPLCONFIGDIR"], exist_ok=True)

    import matplotlib.pyplot as plt

    if ax is None:
        fig = plt.figure(figsize=(10, 8))
        ax = fig.add_subplot(111, projection="3d")
    else:
        fig = ax.figure

    station_position = ground_station_to_cartesian(station)
    satellite_position = satellite_to_cartesian(satellite)
    subsatellite_position = spherical_to_cartesian(
        latitude=satellite.latitude,
        longitude=satellite.longitude,
        radius=EARTH_RADIUS
    )
    visible = is_visible(
        satellite,
        station,
        minimum_elevation=minimum_elevation
    )
    link_color = "tab:green" if visible else "tab:red"

    earth_radius_km = EARTH_RADIUS / 1000
    satellite_position_km = satellite_position / 1000
    station_position_km = station_position / 1000
    subsatellite_position_km = subsatellite_position / 1000

    u = np.linspace(0, 2 * np.pi, 72)
    v = np.linspace(0, np.pi, 36)
    x = earth_radius_km * np.outer(np.cos(u), np.sin(v))
    y = earth_radius_km * np.outer(np.sin(u), np.sin(v))
    z = earth_radius_km * np.outer(np.ones_like(u), np.cos(v))

    ax.plot_surface(
        x,
        y,
        z,
        color="lightskyblue",
        alpha=0.35,
        linewidth=0,
        shade=True
    )

    ax.scatter(
        *station_position_km,
        color="tab:blue",
        s=45,
        label="Ground station"
    )
    ax.scatter(
        *satellite_position_km,
        color="tab:orange",
        s=60,
        label="Satellite"
    )
    ax.scatter(
        *subsatellite_position_km,
        color="tab:purple",
        s=35,
        label="Subsatellite point"
    )
    ax.plot(
        [station_position_km[0], satellite_position_km[0]],
        [station_position_km[1], satellite_position_km[1]],
        [station_position_km[2], satellite_position_km[2]],
        color=link_color,
        linewidth=2,
        label="Line of sight"
    )
    ax.plot(
        [subsatellite_position_km[0], satellite_position_km[0]],
        [subsatellite_position_km[1], satellite_position_km[1]],
        [subsatellite_position_km[2], satellite_position_km[2]],
        color="tab:purple",
        linestyle="--",
        linewidth=1.4,
        label="Subsatellite radial"
    )

    limit = max(earth_radius_km * 1.1, np.linalg.norm(satellite_position_km) * 1.01)
    _set_equal_axes(ax, limit)
    ax.view_init(elev=24, azim=-58)

    ax.set_title("Satellite Geometry")
    ax.set_xlabel("x (km)")
    ax.set_ylabel("y (km)")
    ax.set_zlabel("z (km)")
    ax.legend(
        loc="upper left",
        bbox_to_anchor=(-0.08, 1.0),
        fontsize=9,
        borderaxespad=0,
    )
    ax.text2D(
        -0.08,
        0.73,
        _format_geometry_label(satellite, station),
        transform=ax.transAxes,
        bbox={
            "boxstyle": "round,pad=0.35",
            "facecolor": "white",
            "edgecolor": "0.8",
            "alpha": 0.85,
        }
    )

    if show:
        plt.show()

    return fig, ax
