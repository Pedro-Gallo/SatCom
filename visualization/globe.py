import os

import numpy as np

from geometry.coordinates import (
    ground_station_to_cartesian,
    spherical_to_cartesian,
    satellite_to_cartesian,
)
from geometry.orbital_coordinates import ecef_to_eci
from geometry.satellite_geometry import (
    azimuth_angle,
    elevation_angle,
    is_visible,
    satellite_distance,
)
from geometry.utils import EARTH_RADIUS, EARTH_ROTATION_RATE

EARTH_COLOR = "lightskyblue"
GROUND_STATION_COLOR = "tab:blue"
SATELLITE_COLOR = "tab:orange"
SUBSATELLITE_COLOR = "tab:purple"
VISIBLE_LINK_COLOR = "tab:green"
BLOCKED_LINK_COLOR = "tab:red"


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
    title="Satellite Geometry",
):
    """
    Plots Earth, a ground station, a satellite, and their line of sight.

    Parameters:
        station: GroundStation instance
        satellite: Satellite instance
        minimum_elevation: minimum visibility elevation in radians
        ax: optional matplotlib 3D axes
        show: whether to call matplotlib.pyplot.show()
        title: plot title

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
    link_color = VISIBLE_LINK_COLOR if visible else BLOCKED_LINK_COLOR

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
        color=EARTH_COLOR,
        alpha=0.35,
        linewidth=0,
        shade=True
    )

    ax.scatter(
        *station_position_km,
        color=GROUND_STATION_COLOR,
        s=45,
        label="Ground station"
    )
    ax.scatter(
        *satellite_position_km,
        color=SATELLITE_COLOR,
        s=60,
        label="Satellite"
    )
    ax.scatter(
        *subsatellite_position_km,
        color=SUBSATELLITE_COLOR,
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
        color=SUBSATELLITE_COLOR,
        linestyle="--",
        linewidth=1.4,
        label="Subsatellite radial"
    )

    limit = max(earth_radius_km * 1.1, np.linalg.norm(satellite_position_km) * 1.01)
    _set_equal_axes(ax, limit)
    ax.view_init(elev=24, azim=-58)

    ax.set_title(title)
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


def plot_orbit_eci(
    orbit,
    times,
    station=None,
    greenwich_sidereal_angle=0.0,
    link_sample_index=0,
    ax=None,
    show=True,
    title="Orbit in ECI",
):
    """
    Plots Earth and an orbit sampled at discrete times in ECI.

    Parameters:
        orbit: KeplerianOrbit instance
        times: iterable of sample times in seconds
        station: optional GroundStation instance
        greenwich_sidereal_angle: GSA in radians for station ECEF-to-ECI conversion
        link_sample_index: orbit sample index used for the satellite link
        ax: optional matplotlib 3D axes
        show: whether to call matplotlib.pyplot.show()
        title: plot title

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

    states = orbit.sample(times)
    positions_km = np.array([
        state["position_eci"] / 1000
        for state in states
    ])

    earth_radius_km = EARTH_RADIUS / 1000
    u = np.linspace(0, 2 * np.pi, 72)
    v = np.linspace(0, np.pi, 36)
    x = earth_radius_km * np.outer(np.cos(u), np.sin(v))
    y = earth_radius_km * np.outer(np.sin(u), np.sin(v))
    z = earth_radius_km * np.outer(np.ones_like(u), np.cos(v))

    ax.plot_surface(
        x,
        y,
        z,
        color=EARTH_COLOR,
        alpha=0.35,
        linewidth=0,
        shade=True
    )
    ax.plot(
        positions_km[:, 0],
        positions_km[:, 1],
        positions_km[:, 2],
        color=SATELLITE_COLOR,
        linestyle=":",
        linewidth=2,
        label="Orbit path"
    )
    ax.scatter(
        *positions_km[0],
        color=SATELLITE_COLOR,
        marker="o",
        s=45,
        label="Initial position"
    )
    if station is not None:
        station_position_eci_km = (
            ecef_to_eci(
                ground_station_to_cartesian(station),
                greenwich_sidereal_angle=greenwich_sidereal_angle
            )
            / 1000
        )
        link_index = int(np.clip(link_sample_index, 0, len(positions_km) - 1))
        link_satellite_position_km = positions_km[link_index]

        ax.scatter(
            *station_position_eci_km,
            color=GROUND_STATION_COLOR,
            s=45,
            label="Ground station"
        )
        ax.plot(
            [station_position_eci_km[0], link_satellite_position_km[0]],
            [station_position_eci_km[1], link_satellite_position_km[1]],
            [station_position_eci_km[2], link_satellite_position_km[2]],
            color=VISIBLE_LINK_COLOR,
            linewidth=2,
            label="Link at sample"
        )

    limit = max(earth_radius_km * 1.1, np.max(np.linalg.norm(positions_km, axis=1)) * 1.05)
    _set_equal_axes(ax, limit)
    ax.view_init(elev=24, azim=-58)

    ax.set_title(title)
    ax.set_xlabel("x ECI (km)")
    ax.set_ylabel("y ECI (km)")
    ax.set_zlabel("z ECI (km)")
    ax.legend(
        loc="upper left",
        bbox_to_anchor=(-0.08, 1.0),
        fontsize=9,
        borderaxespad=0,
    )

    if show:
        plt.show()

    return fig, ax


def _elevation_from_eci_positions(satellite_position, station_position):
    station_to_satellite = satellite_position - station_position
    station_to_satellite_unit = (
        station_to_satellite / np.linalg.norm(station_to_satellite)
    )
    local_up_unit = station_position / np.linalg.norm(station_position)

    return np.arcsin(
        np.clip(
            np.dot(station_to_satellite_unit, local_up_unit),
            -1.0,
            1.0
        )
    )


def animate_orbit_link_eci(
    orbit,
    times,
    station,
    initial_greenwich_sidereal_angle=0.0,
    minimum_elevation=0.0,
    earth_rotation_rate=EARTH_ROTATION_RATE,
    ax=None,
    show=True,
    interval=80,
    frame_count=None,
    title="LEO Orbit Animation in ECI",
):
    """
    Animates a satellite moving on a sampled ECI orbit and its station link.

    Parameters:
        orbit: KeplerianOrbit instance
        times: iterable of sample times in seconds
        station: GroundStation instance
        initial_greenwich_sidereal_angle: initial GSA in radians
        minimum_elevation: minimum visibility elevation in radians
        earth_rotation_rate: station rotation rate in rad/s
        ax: optional matplotlib 3D axes
        show: whether to call matplotlib.pyplot.show()
        interval: delay between frames in milliseconds
        frame_count: finite frame count for saved animations; None runs forever
        title: plot title

    Returns:
        (figure, axes, animation)
    """

    os.environ.setdefault("MPLCONFIGDIR", "/tmp/satcom-matplotlib")
    os.makedirs(os.environ["MPLCONFIGDIR"], exist_ok=True)

    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    times = np.asarray(times, dtype=float)
    if len(times) < 2:
        raise ValueError("times must contain at least two samples")

    time_step = times[1] - times[0]
    states = orbit.sample(times)
    satellite_positions = np.array([
        state["position_eci"]
        for state in states
    ])
    station_position_ecef = ground_station_to_cartesian(station)

    satellite_positions_km = satellite_positions / 1000

    def state_positions_at_time(time):
        satellite_position = orbit.state_at_time(time)["position_eci"]
        station_position = ecef_to_eci(
            station_position_ecef,
            greenwich_sidereal_angle=(
                initial_greenwich_sidereal_angle
                + earth_rotation_rate * (time - times[0])
            )
        )

        return satellite_position, station_position

    initial_satellite_position, initial_station_position = state_positions_at_time(
        times[0]
    )
    initial_satellite_position_km = initial_satellite_position / 1000
    initial_station_position_km = initial_station_position / 1000

    if ax is None:
        fig = plt.figure(figsize=(10, 8))
        ax = fig.add_subplot(111, projection="3d")
    else:
        fig = ax.figure

    earth_radius_km = EARTH_RADIUS / 1000
    u = np.linspace(0, 2 * np.pi, 72)
    v = np.linspace(0, np.pi, 36)
    x = earth_radius_km * np.outer(np.cos(u), np.sin(v))
    y = earth_radius_km * np.outer(np.sin(u), np.sin(v))
    z = earth_radius_km * np.outer(np.ones_like(u), np.cos(v))

    ax.plot_surface(
        x,
        y,
        z,
        color=EARTH_COLOR,
        alpha=0.35,
        linewidth=0,
        shade=True
    )
    ax.plot(
        satellite_positions_km[:, 0],
        satellite_positions_km[:, 1],
        satellite_positions_km[:, 2],
        color=SATELLITE_COLOR,
        linestyle=":",
        linewidth=2,
        label="Orbit path"
    )

    satellite_marker = ax.scatter(
        *initial_satellite_position_km,
        color=SATELLITE_COLOR,
        s=55,
        label="Satellite"
    )
    station_marker = ax.scatter(
        *initial_station_position_km,
        color=GROUND_STATION_COLOR,
        s=45,
        label="Ground station"
    )
    link_line, = ax.plot(
        [initial_station_position_km[0], initial_satellite_position_km[0]],
        [initial_station_position_km[1], initial_satellite_position_km[1]],
        [initial_station_position_km[2], initial_satellite_position_km[2]],
        color=VISIBLE_LINK_COLOR,
        linewidth=2,
        label="Link"
    )
    status_text = ax.text2D(
        -0.08,
        0.78,
        "",
        transform=ax.transAxes,
        bbox={
            "boxstyle": "round,pad=0.35",
            "facecolor": "white",
            "edgecolor": "0.8",
            "alpha": 0.85,
        }
    )

    limit = max(
        earth_radius_km * 1.1,
        np.max(np.linalg.norm(satellite_positions_km, axis=1)) * 1.05
    )
    _set_equal_axes(ax, limit)
    ax.view_init(elev=24, azim=-58)

    ax.set_title(title)
    ax.set_xlabel("x ECI (km)")
    ax.set_ylabel("y ECI (km)")
    ax.set_zlabel("z ECI (km)")
    ax.legend(
        loc="upper left",
        bbox_to_anchor=(-0.08, 1.0),
        fontsize=9,
        borderaxespad=0,
    )

    def update(frame_index):
        time = times[0] + frame_index * time_step
        satellite_position, station_position = state_positions_at_time(time)
        satellite_position_km = satellite_position / 1000
        station_position_km = station_position / 1000
        elevation = _elevation_from_eci_positions(
            satellite_position,
            station_position
        )
        distance_km = (
            np.linalg.norm(
                satellite_position
                - station_position
            )
            / 1000
        )
        visible = elevation >= minimum_elevation
        link_color = VISIBLE_LINK_COLOR if visible else BLOCKED_LINK_COLOR

        satellite_marker._offsets3d = (
            [satellite_position_km[0]],
            [satellite_position_km[1]],
            [satellite_position_km[2]],
        )
        station_marker._offsets3d = (
            [station_position_km[0]],
            [station_position_km[1]],
            [station_position_km[2]],
        )
        link_line.set_data(
            [station_position_km[0], satellite_position_km[0]],
            [station_position_km[1], satellite_position_km[1]],
        )
        link_line.set_3d_properties(
            [station_position_km[2], satellite_position_km[2]]
        )
        link_line.set_color(link_color)
        status_text.set_text(
            f"Time: {time / 60:.1f} min\n"
            f"Distance: {distance_km:.1f} km\n"
            f"Elevation: {np.rad2deg(elevation):.1f} deg"
        )

        return satellite_marker, station_marker, link_line, status_text

    animation = FuncAnimation(
        fig,
        update,
        frames=frame_count,
        interval=interval,
        blit=False,
        cache_frame_data=False,
    )
    update(0)

    if show:
        plt.show()

    return fig, ax, animation
