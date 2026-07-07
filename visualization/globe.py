import os
import struct
from functools import lru_cache
from pathlib import Path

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
EARTH_ALPHA = 0.4
LAND_OUTLINE_COLOR = "green"
LAND_OUTLINE_ALPHA = 0.7
LAND_OUTLINE_RADIUS_SCALE = 1.005
GROUND_STATION_RADIUS_SCALE = 1.02
GROUND_STATION_COLOR = "tab:red"
SATELLITE_COLOR = "tab:orange"
SUBSATELLITE_COLOR = "tab:purple"
VISIBLE_LINK_COLOR = "tab:green"
BLOCKED_LINK_COLOR = "tab:red"
TRACKED_SATELLITE_COLOR = SATELLITE_COLOR
ORBIT_PATH_ALPHA = 0.38

COARSE_LAND_OUTLINES_DEG = [
    [
        (72, -165), (70, -135), (55, -125), (50, -100), (30, -115),
        (15, -100), (8, -80), (25, -70), (45, -60), (60, -75),
        (70, -95), (72, -165),
    ],
    [
        (12, -80), (8, -65), (-5, -50), (-20, -40), (-55, -70),
        (-45, -75), (-20, -70), (0, -80), (12, -80),
    ],
    [
        (35, -10), (60, -10), (70, 30), (55, 60), (45, 100),
        (60, 140), (35, 150), (10, 110), (5, 75), (25, 45),
        (35, 20), (35, -10),
    ],
    [
        (35, -17), (30, 10), (10, 35), (-5, 30), (-35, 20),
        (-35, 10), (-15, -15), (10, -15), (35, -17),
    ],
    [
        (-10, 110), (-15, 155), (-35, 150), (-45, 115), (-25, 110),
        (-10, 110),
    ],
    [
        (72, -45), (80, -20), (75, 25), (65, 15), (60, -35),
        (72, -45),
    ],
]
PROJECT_ROOT = Path(__file__).resolve().parents[1]
COASTLINE_SHP_PATH = (
    PROJECT_ROOT
    / "data"
    / "coastline"
    / "ne_110m_coastline"
    / "ne_110m_coastline.shp"
)
COASTLINE_FALLBACK_PATHS = (
    PROJECT_ROOT
    / "ref"
    / "coastline"
    / "ne_110m_coastline"
    / "ne_110m_coastline.shp",
    PROJECT_ROOT
    / "ref"
    / "costline"
    / "ne_110m_coastline"
    / "ne_110m_coastline.shp",
)


def _set_equal_axes(ax, limit):
    ax.set_xlim(-limit, limit)
    ax.set_ylim(-limit, limit)
    ax.set_zlim(-limit, limit)
    ax.set_box_aspect((1, 1, 1))


def _hide_3d_axes(ax):
    ax.set_axis_off()


def _earth_surface_grid(earth_radius_km):
    u = np.linspace(0, 2 * np.pi, 72)
    v = np.linspace(0, np.pi, 36)

    return (
        earth_radius_km * np.outer(np.cos(u), np.sin(v)),
        earth_radius_km * np.outer(np.sin(u), np.sin(v)),
        earth_radius_km * np.outer(np.ones_like(u), np.cos(v)),
    )


def _read_polyline_shapefile(path):
    outlines = []

    with path.open("rb") as shapefile:
        shapefile.seek(100)

        while True:
            record_header = shapefile.read(8)
            if len(record_header) == 0:
                break
            if len(record_header) < 8:
                raise ValueError("invalid shapefile record header")

            _, content_length_words = struct.unpack(">2i", record_header)
            content = shapefile.read(content_length_words * 2)
            if len(content) < 44:
                continue

            shape_type = struct.unpack("<i", content[:4])[0]
            if shape_type != 3:  # PolyLine
                continue

            num_parts, num_points = struct.unpack("<2i", content[36:44])
            parts_offset = 44
            points_offset = parts_offset + 4 * num_parts
            parts = list(struct.unpack(
                f"<{num_parts}i",
                content[parts_offset:points_offset]
            ))
            parts.append(num_points)

            for start, end in zip(parts[:-1], parts[1:]):
                outline = []
                for point_index in range(start, end):
                    point_offset = points_offset + point_index * 16
                    longitude, latitude = struct.unpack(
                        "<2d",
                        content[point_offset:point_offset + 16]
                    )
                    outline.append((latitude, longitude))

                if len(outline) >= 2:
                    outlines.append(outline)

    return outlines


@lru_cache(maxsize=1)
def _load_land_outlines_deg():
    for path in (COASTLINE_SHP_PATH, *COASTLINE_FALLBACK_PATHS):
        if path.exists():
            return _read_polyline_shapefile(path)

    return COARSE_LAND_OUTLINES_DEG


def _land_outline_positions_km(points_deg, greenwich_sidereal_angle=0.0):
    positions = np.array([
        spherical_to_cartesian(
            latitude=np.deg2rad(latitude),
            longitude=np.deg2rad(longitude),
            radius=EARTH_RADIUS * LAND_OUTLINE_RADIUS_SCALE
        )
        for latitude, longitude in points_deg
    ])

    if greenwich_sidereal_angle != 0.0:
        positions = ecef_to_eci(
            positions,
            greenwich_sidereal_angle=greenwich_sidereal_angle
        )

    return positions / 1000


def _surface_position_for_display(position):
    return position * GROUND_STATION_RADIUS_SCALE


def _subsatellite_position_for_display(satellite_position):
    satellite_norm = np.linalg.norm(satellite_position)
    if satellite_norm <= 0:
        raise ValueError("satellite position norm must be positive")

    return (
        satellite_position
        / satellite_norm
        * EARTH_RADIUS
        * GROUND_STATION_RADIUS_SCALE
    )


def _plot_earth(ax, greenwich_sidereal_angle=0.0):
    earth_radius_km = EARTH_RADIUS / 1000
    x, y, z = _earth_surface_grid(earth_radius_km)

    ax.plot_surface(
        x,
        y,
        z,
        color=EARTH_COLOR,
        alpha=EARTH_ALPHA,
        linewidth=0,
        shade=True,
        zorder=0,
    )

    land_lines = []
    for outline in _load_land_outlines_deg():
        positions_km = _land_outline_positions_km(
            outline,
            greenwich_sidereal_angle=greenwich_sidereal_angle
        )
        line, = ax.plot(
            positions_km[:, 0],
            positions_km[:, 1],
            positions_km[:, 2],
            color=LAND_OUTLINE_COLOR,
            linewidth=1.8,
            alpha=LAND_OUTLINE_ALPHA,
            zorder=3,
        )
        land_lines.append(line)

    return land_lines


def _format_geometry_label(satellite, station):
    distance_km = satellite_distance(satellite, station) / 1000
    elevation_deg = np.rad2deg(elevation_angle(satellite, station))
    azimuth_deg = np.rad2deg(azimuth_angle(satellite, station))

    return (
        f"Distance: {distance_km:.1f} km\n"
        f"Elevation: {elevation_deg:.1f} deg\n"
        f"Azimuth: {azimuth_deg:.1f} deg"
    )


def _format_optional_distance(distance_m):
    if distance_m is None:
        return "N/A"

    return f"{distance_m / 1000:.1f} km"


def _format_optional_angle(angle_rad):
    if angle_rad is None:
        return "N/A"

    return f"{np.rad2deg(angle_rad):.1f} deg"


def _format_optional_db(value):
    if value is None:
        return "N/A"

    return f"{value:.1f} dB"


def _format_optional_dbw(value):
    if value is None:
        return "N/A"

    return f"{value:.1f} dBW"


def _format_subsatellite_point(sample):
    if (
        sample.subsatellite_latitude_rad is None
        or sample.subsatellite_longitude_rad is None
    ):
        return "N/A"

    return (
        f"lat {np.rad2deg(sample.subsatellite_latitude_rad):.1f} deg, "
        f"lon {np.rad2deg(sample.subsatellite_longitude_rad):.1f} deg"
    )


def _format_link_margin(link_budget_result):
    if link_budget_result is None or link_budget_result.margin_db is None:
        return "N/A"

    return _format_optional_db(link_budget_result.margin_db)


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
    station_position_km = _surface_position_for_display(station_position) / 1000
    subsatellite_position_km = subsatellite_position / 1000

    _plot_earth(ax)

    ax.scatter(
        *station_position_km,
        color=GROUND_STATION_COLOR,
        edgecolors="black",
        linewidths=0.6,
        s=58,
        label="Ground station",
        depthshade=False,
        zorder=5,
    )
    ax.scatter(
        *satellite_position_km,
        color=SATELLITE_COLOR,
        edgecolors="black",
        linewidths=0.6,
        s=70,
        label="Satellite",
        depthshade=False,
        zorder=6,
    )
    ax.scatter(
        *subsatellite_position_km,
        color=SUBSATELLITE_COLOR,
        edgecolors="black",
        linewidths=0.5,
        s=42,
        label="Subsatellite point",
        depthshade=False,
        zorder=5,
    )
    ax.plot(
        [station_position_km[0], satellite_position_km[0]],
        [station_position_km[1], satellite_position_km[1]],
        [station_position_km[2], satellite_position_km[2]],
        color=link_color,
        linewidth=2,
        label="Line of sight",
        zorder=4,
    )
    ax.plot(
        [subsatellite_position_km[0], satellite_position_km[0]],
        [subsatellite_position_km[1], satellite_position_km[1]],
        [subsatellite_position_km[2], satellite_position_km[2]],
        color=SUBSATELLITE_COLOR,
        linestyle="--",
        linewidth=1.4,
        label="Subsatellite radial",
        zorder=4,
    )

    limit = max(earth_radius_km * 1.1, np.linalg.norm(satellite_position_km) * 1.01)
    _set_equal_axes(ax, limit)
    _hide_3d_axes(ax)
    ax.view_init(elev=24, azim=-58)

    ax.set_title(title)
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
    _plot_earth(
        ax,
        greenwich_sidereal_angle=greenwich_sidereal_angle
    )
    ax.plot(
        positions_km[:, 0],
        positions_km[:, 1],
        positions_km[:, 2],
        color=SATELLITE_COLOR,
        linestyle=":",
        linewidth=2.8,
        label="Orbit path",
        zorder=3,
    )
    ax.scatter(
        *positions_km[0],
        color=SATELLITE_COLOR,
        marker="o",
        edgecolors="black",
        linewidths=0.6,
        s=56,
        label="Initial position",
        depthshade=False,
        zorder=6,
    )
    if station is not None:
        station_position_eci = ecef_to_eci(
            ground_station_to_cartesian(station),
            greenwich_sidereal_angle=greenwich_sidereal_angle
        )
        station_position_eci_km = (
            _surface_position_for_display(station_position_eci) / 1000
        )
        link_index = int(np.clip(link_sample_index, 0, len(positions_km) - 1))
        link_satellite_position_km = positions_km[link_index]

        ax.scatter(
            *station_position_eci_km,
            color=GROUND_STATION_COLOR,
            edgecolors="black",
            linewidths=0.6,
            s=58,
            label="Ground station",
            depthshade=False,
            zorder=5,
        )
        ax.plot(
            [station_position_eci_km[0], link_satellite_position_km[0]],
            [station_position_eci_km[1], link_satellite_position_km[1]],
            [station_position_eci_km[2], link_satellite_position_km[2]],
            color=VISIBLE_LINK_COLOR,
            linewidth=2,
            label="Link at sample",
            zorder=4,
        )

    limit = max(earth_radius_km * 1.1, np.max(np.linalg.norm(positions_km, axis=1)) * 1.05)
    _set_equal_axes(ax, limit)
    _hide_3d_axes(ax)
    ax.view_init(elev=24, azim=-58)

    ax.set_title(title)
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
    initial_station_position_km = (
        _surface_position_for_display(initial_station_position) / 1000
    )
    initial_subsatellite_position_km = (
        _subsatellite_position_for_display(initial_satellite_position) / 1000
    )

    if ax is None:
        fig = plt.figure(figsize=(10, 8))
        ax = fig.add_subplot(111, projection="3d")
    else:
        fig = ax.figure

    earth_radius_km = EARTH_RADIUS / 1000
    land_lines = _plot_earth(
        ax,
        greenwich_sidereal_angle=initial_greenwich_sidereal_angle
    )
    ax.plot(
        satellite_positions_km[:, 0],
        satellite_positions_km[:, 1],
        satellite_positions_km[:, 2],
        color=SATELLITE_COLOR,
        linestyle=":",
        linewidth=2.8,
        label="Orbit path",
        zorder=3,
    )

    satellite_marker = ax.scatter(
        *initial_satellite_position_km,
        color=SATELLITE_COLOR,
        edgecolors="black",
        linewidths=0.6,
        s=68,
        label="Satellite",
        depthshade=False,
        zorder=6,
    )
    station_marker = ax.scatter(
        *initial_station_position_km,
        color=GROUND_STATION_COLOR,
        edgecolors="black",
        linewidths=0.6,
        s=58,
        label="Ground station",
        depthshade=False,
        zorder=5,
    )
    subsatellite_marker = ax.scatter(
        *initial_subsatellite_position_km,
        color=SUBSATELLITE_COLOR,
        edgecolors="black",
        linewidths=0.5,
        s=42,
        label="Subsatellite point",
        depthshade=False,
        zorder=5,
    )
    link_line, = ax.plot(
        [initial_station_position_km[0], initial_satellite_position_km[0]],
        [initial_station_position_km[1], initial_satellite_position_km[1]],
        [initial_station_position_km[2], initial_satellite_position_km[2]],
        color=VISIBLE_LINK_COLOR,
        linewidth=2,
        label="Link",
        zorder=4,
    )
    subsatellite_line, = ax.plot(
        [initial_subsatellite_position_km[0], initial_satellite_position_km[0]],
        [initial_subsatellite_position_km[1], initial_satellite_position_km[1]],
        [initial_subsatellite_position_km[2], initial_satellite_position_km[2]],
        color=SUBSATELLITE_COLOR,
        linestyle="--",
        linewidth=1.2,
        label="Subsatellite radial",
        zorder=4,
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
    _hide_3d_axes(ax)
    ax.view_init(elev=24, azim=-58)

    ax.set_title(title)
    ax.legend(
        loc="upper left",
        bbox_to_anchor=(-0.08, 1.0),
        fontsize=9,
        borderaxespad=0,
    )

    def update(frame_index):
        time = times[0] + frame_index * time_step
        greenwich_sidereal_angle = (
            initial_greenwich_sidereal_angle
            + earth_rotation_rate * (time - times[0])
        )
        satellite_position, station_position = state_positions_at_time(time)
        satellite_position_km = satellite_position / 1000
        station_position_km = (
            _surface_position_for_display(station_position) / 1000
        )
        subsatellite_position_km = (
            _subsatellite_position_for_display(satellite_position) / 1000
        )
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
        subsatellite_marker._offsets3d = (
            [subsatellite_position_km[0]],
            [subsatellite_position_km[1]],
            [subsatellite_position_km[2]],
        )
        link_line.set_data(
            [station_position_km[0], satellite_position_km[0]],
            [station_position_km[1], satellite_position_km[1]],
        )
        link_line.set_3d_properties(
            [station_position_km[2], satellite_position_km[2]]
        )
        link_line.set_color(link_color)
        subsatellite_line.set_data(
            [subsatellite_position_km[0], satellite_position_km[0]],
            [subsatellite_position_km[1], satellite_position_km[1]],
        )
        subsatellite_line.set_3d_properties(
            [subsatellite_position_km[2], satellite_position_km[2]]
        )
        for land_line, outline in zip(land_lines, _load_land_outlines_deg()):
            positions_km = _land_outline_positions_km(
                outline,
                greenwich_sidereal_angle=greenwich_sidereal_angle
            )
            land_line.set_data(
                positions_km[:, 0],
                positions_km[:, 1],
            )
            land_line.set_3d_properties(
                positions_km[:, 2]
            )
        status_text.set_text(
            f"Time: {time / 60:.1f} min\n"
            f"Distance: {distance_km:.1f} km\n"
            f"Elevation: {np.rad2deg(elevation):.1f} deg"
        )

        return (
            satellite_marker,
            station_marker,
            subsatellite_marker,
            link_line,
            subsatellite_line,
            status_text,
            *land_lines,
        )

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


def animate_constellation_links(
    samples,
    show=True,
    interval=180,
    frame_count=None,
    title="Constellation Link Animation",
):
    """
    Animates a tracked satellite choosing the closest visible ground station.

    Parameters:
        samples: sequence returned by simulate_tracked_satellite_links
        show: whether to call matplotlib.pyplot.show()
        interval: delay between frames in milliseconds
        frame_count: finite frame count for saved animations; None runs forever
        title: plot title

    Returns:
        (figure, axes, animation)
    """

    if not samples:
        raise ValueError("samples must not be empty")

    os.environ.setdefault("MPLCONFIGDIR", "/tmp/satcom-matplotlib")
    os.makedirs(os.environ["MPLCONFIGDIR"], exist_ok=True)

    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    sample_count = len(samples)
    time_minutes = np.array([
        sample.time / 60
        for sample in samples
    ])
    elevation_deg = np.array([
        np.rad2deg(sample.elevation_rad)
        if sample.elevation_rad is not None
        else 0.0
        for sample in samples
    ])
    destination_elevation_deg = np.array([
        np.rad2deg(sample.destination_elevation_rad)
        if sample.destination_elevation_rad is not None
        else 0.0
        for sample in samples
    ])
    cn_db = np.array([
        sample.cn_db if sample.cn_db is not None else 0.0
        for sample in samples
    ])
    azimuth_deg = np.array([
        np.rad2deg(sample.azimuth_rad)
        if sample.azimuth_rad is not None
        else 0.0
        for sample in samples
    ])
    destination_azimuth_deg = np.array([
        np.rad2deg(sample.destination_azimuth_rad)
        if sample.destination_azimuth_rad is not None
        else 0.0
        for sample in samples
    ])
    received_power_dbw = np.array([
        sample.link_budget_result.received_power_dbw
        if sample.link_budget_result is not None
        else 0.0
        for sample in samples
    ])
    has_cn = any(sample.cn_db is not None for sample in samples)
    has_received_power = any(
        sample.link_budget_result is not None
        for sample in samples
    )
    has_destination_angles = any(
        sample.destination_elevation_rad is not None
        or sample.destination_azimuth_rad is not None
        for sample in samples
    )

    first_sample = samples[0]
    satellite_names = list(first_sample.satellite_positions_eci.keys())
    station_names = list(first_sample.station_positions_eci.keys())
    initial_selected_satellite_name = (
        first_sample.selected_satellite_name
        or first_sample.tracked_satellite_name
    )
    if not initial_selected_satellite_name:
        initial_selected_satellite_name = satellite_names[0]
    other_satellite_names = [
        name for name in satellite_names
        if name != initial_selected_satellite_name
    ]

    fig = plt.figure(figsize=(17.5, 9.5))
    grid = fig.add_gridspec(
        2,
        3,
        width_ratios=[3.1, 1.05, 1.05],
        height_ratios=[1, 1],
        wspace=0.22,
        hspace=0.28,
    )
    ax = fig.add_subplot(grid[:, 0], projection="3d")
    elevation_ax = fig.add_subplot(grid[0, 1])
    azimuth_ax = fig.add_subplot(grid[0, 2])
    cn_ax = fig.add_subplot(grid[1, 1])
    received_power_ax = fig.add_subplot(grid[1, 2])

    land_lines = _plot_earth(ax)

    def positions_km(position_map, names):
        return np.array([
            position_map[name] / 1000
            for name in names
        ])

    def surface_positions_km(position_map, names):
        return np.array([
            _surface_position_for_display(position_map[name]) / 1000
            for name in names
        ])

    initial_other_satellites_km = positions_km(
        first_sample.satellite_positions_eci,
        other_satellite_names,
    ) if other_satellite_names else np.empty((0, 3))
    initial_tracked_satellite_km = (
        first_sample.satellite_positions_eci[initial_selected_satellite_name] / 1000
    )
    initial_tracked_subsatellite_km = (
        _subsatellite_position_for_display(
            first_sample.satellite_positions_eci[initial_selected_satellite_name]
        )
        / 1000
    )
    initial_tracked_station_names = [
        station_name
        for station_name in (
            first_sample.tracked_station_name,
            first_sample.source_station_name,
            first_sample.destination_station_name,
        )
        if station_name is not None
    ]
    initial_station_names = [
        name for name in station_names
        if name not in initial_tracked_station_names
    ]
    initial_stations_km = surface_positions_km(
        first_sample.station_positions_eci,
        initial_station_names,
    )
    initial_tracked_stations_km = surface_positions_km(
        first_sample.station_positions_eci,
        initial_tracked_station_names,
    ) if initial_tracked_station_names else np.empty((0, 3))

    path_by_satellite = {
        satellite_name: np.array([
            sample.satellite_positions_eci[satellite_name] / 1000
            for sample in samples
        ])
        for satellite_name in satellite_names
    }

    for satellite_name in other_satellite_names:
        path_km = path_by_satellite[satellite_name]
        ax.plot(
            path_km[:, 0],
            path_km[:, 1],
            path_km[:, 2],
            color=SATELLITE_COLOR,
            linestyle=":",
            linewidth=1.5,
            alpha=ORBIT_PATH_ALPHA,
            zorder=3,
        )

    tracked_path_km = path_by_satellite[initial_selected_satellite_name]
    ax.plot(
        tracked_path_km[:, 0],
        tracked_path_km[:, 1],
        tracked_path_km[:, 2],
        color=SATELLITE_COLOR,
        linestyle=":",
        linewidth=2.4,
        alpha=0.62,
        label="Satellite path",
        zorder=3,
    )

    if len(initial_other_satellites_km) > 0:
        satellite_markers = ax.scatter(
            initial_other_satellites_km[:, 0],
            initial_other_satellites_km[:, 1],
            initial_other_satellites_km[:, 2],
            color=SATELLITE_COLOR,
            edgecolors="black",
            linewidths=0.45,
            s=42,
            alpha=0.86,
            label="Satellites",
            depthshade=False,
            zorder=5,
        )
    else:
        satellite_markers = ax.scatter(
            [],
            [],
            [],
            color=SATELLITE_COLOR,
            edgecolors="black",
            linewidths=0.45,
            depthshade=False,
            zorder=5,
        )

    tracked_marker = ax.scatter(
        *initial_tracked_satellite_km,
        color=TRACKED_SATELLITE_COLOR,
        edgecolors="black",
        linewidths=0.8,
        marker="^",
        s=96,
        label="Selected satellite",
        depthshade=False,
        zorder=6,
    )
    station_markers = ax.scatter(
        initial_stations_km[:, 0] if len(initial_stations_km) else [],
        initial_stations_km[:, 1] if len(initial_stations_km) else [],
        initial_stations_km[:, 2] if len(initial_stations_km) else [],
        color=GROUND_STATION_COLOR,
        edgecolors="black",
        linewidths=0.6,
        s=58,
        label="Ground stations",
        depthshade=False,
        zorder=5,
    )
    tracked_station_markers = ax.scatter(
        initial_tracked_stations_km[:, 0] if len(initial_tracked_stations_km) else [],
        initial_tracked_stations_km[:, 1] if len(initial_tracked_stations_km) else [],
        initial_tracked_stations_km[:, 2] if len(initial_tracked_stations_km) else [],
        color=GROUND_STATION_COLOR,
        edgecolors="black",
        linewidths=0.8,
        marker="^",
        s=82,
        label="Tracked stations",
        depthshade=False,
        zorder=6,
    )
    subsatellite_marker = ax.scatter(
        *initial_tracked_subsatellite_km,
        color=SUBSATELLITE_COLOR,
        edgecolors="black",
        linewidths=0.5,
        s=42,
        label="Subsatellite point",
        depthshade=False,
        zorder=5,
    )
    subsatellite_line, = ax.plot(
        [initial_tracked_subsatellite_km[0], initial_tracked_satellite_km[0]],
        [initial_tracked_subsatellite_km[1], initial_tracked_satellite_km[1]],
        [initial_tracked_subsatellite_km[2], initial_tracked_satellite_km[2]],
        color=SUBSATELLITE_COLOR,
        linestyle="--",
        linewidth=1.2,
        label="Subsatellite radial",
        zorder=4,
    )
    link_line, = ax.plot(
        [],
        [],
        [],
        color=VISIBLE_LINK_COLOR,
        linewidth=2.3,
        label="Active link",
        zorder=4,
    )
    destination_link_line, = ax.plot(
        [],
        [],
        [],
        color=VISIBLE_LINK_COLOR,
        linewidth=1.8,
        linestyle="--",
        label="Destination link",
        zorder=4,
    )
    status_text = ax.text2D(
        0.02,
        0.03,
        "",
        transform=ax.transAxes,
        bbox={
            "boxstyle": "round,pad=0.35",
            "facecolor": "white",
            "edgecolor": "0.8",
            "alpha": 0.85,
        },
    )

    all_positions_km = []
    for sample in samples:
        all_positions_km.extend(position / 1000 for position in sample.satellite_positions_eci.values())
        all_positions_km.extend(
            _surface_position_for_display(position) / 1000
            for position in sample.station_positions_eci.values()
        )
    all_positions_km = np.array(all_positions_km)
    limit = max(
        EARTH_RADIUS / 1000 * 1.1,
        np.max(np.linalg.norm(all_positions_km, axis=1)) * 1.05,
    )
    _set_equal_axes(ax, limit)
    _hide_3d_axes(ax)
    ax.view_init(elev=24, azim=-58)
    ax.set_title(title)
    ax.legend(
        loc="upper left",
        bbox_to_anchor=(0.0, 1.0),
        fontsize=9,
        borderaxespad=0,
    )

    elevation_line, = elevation_ax.plot(
        [],
        [],
        color=VISIBLE_LINK_COLOR,
        linewidth=2,
        label="Source" if has_destination_angles else None,
    )
    elevation_marker, = elevation_ax.plot(
        [],
        [],
        marker="o",
        markersize=4,
        color=VISIBLE_LINK_COLOR,
    )
    destination_elevation_line, = elevation_ax.plot(
        [],
        [],
        color=VISIBLE_LINK_COLOR,
        linestyle="--",
        linewidth=1.8,
        label="Destination",
    )
    destination_elevation_marker, = elevation_ax.plot(
        [],
        [],
        marker="o",
        markersize=4,
        color=VISIBLE_LINK_COLOR,
        alpha=0.75,
    )
    elevation_ax.set_xlabel("time (min)")
    elevation_ax.set_ylabel("elevation (deg)")
    elevation_ax.set_title("Elevation")
    elevation_ax.grid(True, alpha=0.3)
    elevation_ax.set_xlim(time_minutes[0], time_minutes[-1])
    elevation_source_max = np.max(elevation_deg)
    elevation_destination_max = (
        np.max(destination_elevation_deg)
        if has_destination_angles
        else 0.0
    )
    elevation_limit = max(
        10.0,
        elevation_source_max * 1.1,
        elevation_destination_max * 1.1,
    )
    elevation_ax.set_ylim(0, elevation_limit)
    if has_destination_angles:
        elevation_ax.legend(loc="upper right", fontsize=8)

    azimuth_line, = azimuth_ax.plot(
        [],
        [],
        color=SUBSATELLITE_COLOR,
        linewidth=2,
        label="Source" if has_destination_angles else None,
    )
    azimuth_marker, = azimuth_ax.plot(
        [],
        [],
        marker="o",
        markersize=4,
        color=SUBSATELLITE_COLOR,
    )
    destination_azimuth_line, = azimuth_ax.plot(
        [],
        [],
        color=SUBSATELLITE_COLOR,
        linestyle="--",
        linewidth=1.8,
        label="Destination",
    )
    destination_azimuth_marker, = azimuth_ax.plot(
        [],
        [],
        marker="o",
        markersize=4,
        color=SUBSATELLITE_COLOR,
        alpha=0.75,
    )
    azimuth_ax.set_xlabel("time (min)")
    azimuth_ax.set_ylabel("azimuth (deg)")
    azimuth_ax.set_title("Azimuth")
    azimuth_ax.grid(True, alpha=0.3)
    azimuth_ax.set_xlim(time_minutes[0], time_minutes[-1])
    azimuth_ax.set_ylim(0, 360)
    if has_destination_angles:
        azimuth_ax.legend(loc="upper right", fontsize=8)

    if has_cn:
        cn_line, = cn_ax.plot(
            [],
            [],
            color=SATELLITE_COLOR,
            linewidth=2,
        )
        cn_marker, = cn_ax.plot(
            [],
            [],
            marker="o",
            markersize=4,
            color=SATELLITE_COLOR,
        )
    else:
        cn_line, = cn_ax.plot([], [], color=SATELLITE_COLOR, linewidth=2)
        cn_marker, = cn_ax.plot(
            [],
            [],
            marker="o",
            markersize=4,
            color=SATELLITE_COLOR,
        )
        cn_ax.text(
            0.5,
            0.5,
            "C/N not configured",
            transform=cn_ax.transAxes,
            ha="center",
            va="center",
            color="0.4",
        )
    cn_ax.set_xlabel("time (min)")
    cn_ax.set_ylabel("C/N (dB)")
    cn_ax.set_title("C/N")
    cn_ax.grid(True, alpha=0.3)
    cn_ax.set_xlim(time_minutes[0], time_minutes[-1])
    if has_cn:
        cn_min = np.min(cn_db)
        cn_max = np.max(cn_db)
        cn_padding = max(1.0, (cn_max - cn_min) * 0.1)
        cn_ax.set_ylim(cn_min - cn_padding, cn_max + cn_padding)
    else:
        cn_ax.set_ylim(0, 1)

    if has_received_power:
        received_power_line, = received_power_ax.plot(
            [],
            [],
            color="tab:blue",
            linewidth=2,
        )
        received_power_marker, = received_power_ax.plot(
            [],
            [],
            marker="o",
            markersize=4,
            color="tab:blue",
        )
    else:
        received_power_line, = received_power_ax.plot(
            [],
            [],
            color="tab:blue",
            linewidth=2,
        )
        received_power_marker, = received_power_ax.plot(
            [],
            [],
            marker="o",
            markersize=4,
            color="tab:blue",
        )
        received_power_ax.text(
            0.5,
            0.5,
            "Prx not configured",
            transform=received_power_ax.transAxes,
            ha="center",
            va="center",
            color="0.4",
        )
    received_power_ax.set_xlabel("time (min)")
    received_power_ax.set_ylabel("Prx (dBW)")
    received_power_ax.set_title("Received Power")
    received_power_ax.grid(True, alpha=0.3)
    received_power_ax.set_xlim(time_minutes[0], time_minutes[-1])
    if has_received_power:
        received_power_min = min(0.0, np.min(received_power_dbw) * 1.05)
        received_power_max = max(0.0, np.max(received_power_dbw) * 0.95)
        if received_power_min == received_power_max:
            received_power_min -= 1.0
            received_power_max += 1.0
        received_power_ax.set_ylim(received_power_min, received_power_max)
    else:
        received_power_ax.set_ylim(0, 1)

    def update(frame_index):
        sample = samples[frame_index % sample_count]
        selected_satellite_name = (
            sample.selected_satellite_name
            or sample.tracked_satellite_name
            or initial_selected_satellite_name
        )
        frame_other_satellite_names = [
            name for name in satellite_names
            if name != selected_satellite_name
        ]
        other_satellites_km = positions_km(
            sample.satellite_positions_eci,
            frame_other_satellite_names,
        ) if frame_other_satellite_names else np.empty((0, 3))
        tracked_satellite_km = (
            sample.satellite_positions_eci[selected_satellite_name] / 1000
        )
        tracked_subsatellite_km = (
            _subsatellite_position_for_display(
                sample.satellite_positions_eci[selected_satellite_name]
            )
            / 1000
        )
        tracked_station_names = [
            station_name
            for station_name in (
                sample.tracked_station_name,
                sample.source_station_name,
                sample.destination_station_name,
            )
            if station_name is not None
        ]
        frame_station_names = [
            name for name in station_names
            if name not in tracked_station_names
        ]
        stations_km = surface_positions_km(
            sample.station_positions_eci,
            frame_station_names,
        ) if frame_station_names else np.empty((0, 3))
        tracked_stations_km = surface_positions_km(
            sample.station_positions_eci,
            tracked_station_names,
        ) if tracked_station_names else np.empty((0, 3))

        satellite_markers._offsets3d = (
            other_satellites_km[:, 0] if len(other_satellites_km) else [],
            other_satellites_km[:, 1] if len(other_satellites_km) else [],
            other_satellites_km[:, 2] if len(other_satellites_km) else [],
        )
        tracked_marker._offsets3d = (
            [tracked_satellite_km[0]],
            [tracked_satellite_km[1]],
            [tracked_satellite_km[2]],
        )
        station_markers._offsets3d = (
            stations_km[:, 0] if len(stations_km) else [],
            stations_km[:, 1] if len(stations_km) else [],
            stations_km[:, 2] if len(stations_km) else [],
        )
        tracked_station_markers._offsets3d = (
            tracked_stations_km[:, 0] if len(tracked_stations_km) else [],
            tracked_stations_km[:, 1] if len(tracked_stations_km) else [],
            tracked_stations_km[:, 2] if len(tracked_stations_km) else [],
        )
        subsatellite_marker._offsets3d = (
            [tracked_subsatellite_km[0]],
            [tracked_subsatellite_km[1]],
            [tracked_subsatellite_km[2]],
        )
        subsatellite_line.set_data(
            [tracked_subsatellite_km[0], tracked_satellite_km[0]],
            [tracked_subsatellite_km[1], tracked_satellite_km[1]],
        )
        subsatellite_line.set_3d_properties(
            [tracked_subsatellite_km[2], tracked_satellite_km[2]]
        )
        greenwich_sidereal_angle = (
            EARTH_ROTATION_RATE * (sample.time - samples[0].time)
        )
        for land_line, outline in zip(land_lines, _load_land_outlines_deg()):
            outline_positions_km = _land_outline_positions_km(
                outline,
                greenwich_sidereal_angle=greenwich_sidereal_angle,
            )
            land_line.set_data(
                outline_positions_km[:, 0],
                outline_positions_km[:, 1],
            )
            land_line.set_3d_properties(
                outline_positions_km[:, 2]
            )

        if sample.visible and sample.selected_station_name is not None:
            selected_station_km = (
                _surface_position_for_display(
                    sample.station_positions_eci[sample.selected_station_name]
                )
                / 1000
            )
            link_line.set_data(
                [selected_station_km[0], tracked_satellite_km[0]],
                [selected_station_km[1], tracked_satellite_km[1]],
            )
            link_line.set_3d_properties(
                [selected_station_km[2], tracked_satellite_km[2]]
            )
            link_line.set_color(VISIBLE_LINK_COLOR)
            if sample.source_station_name and sample.destination_station_name:
                source_station_km = (
                    _surface_position_for_display(
                        sample.station_positions_eci[sample.source_station_name]
                    )
                    / 1000
                )
                destination_station_km = (
                    _surface_position_for_display(
                        sample.station_positions_eci[
                            sample.destination_station_name
                        ]
                    )
                    / 1000
                )
                link_line.set_data(
                    [source_station_km[0], tracked_satellite_km[0]],
                    [source_station_km[1], tracked_satellite_km[1]],
                )
                link_line.set_3d_properties(
                    [source_station_km[2], tracked_satellite_km[2]]
                )
                destination_link_line.set_data(
                    [destination_station_km[0], tracked_satellite_km[0]],
                    [destination_station_km[1], tracked_satellite_km[1]],
                )
                destination_link_line.set_3d_properties(
                    [destination_station_km[2], tracked_satellite_km[2]]
                )
            else:
                destination_link_line.set_data([], [])
                destination_link_line.set_3d_properties([])
        else:
            link_line.set_data([], [])
            link_line.set_3d_properties([])
            destination_link_line.set_data([], [])
            destination_link_line.set_3d_properties([])

        if sample.source_station_name and sample.destination_station_name:
            station_lines = [
                f"Source: {sample.source_station_name}",
                f"Destination: {sample.destination_station_name}",
            ]
        else:
            selected_text = (
                sample.selected_station_name
                if sample.visible and sample.selected_station_name is not None
                else "No visible station"
            )
            station_lines = [f"Station: {selected_text}"]

        cn_label = (
            "Total C/N"
            if sample.source_station_name and sample.destination_station_name
            else "C/N"
        )
        status_lines = [
            f"Time: {sample.time / 60:.1f} min",
            f"Status: {'Visible' if sample.visible else 'No link'}",
            f"Satellite: {selected_satellite_name}",
            *station_lines,
            f"Distance: {_format_optional_distance(sample.distance_m)}",
            f"Elevation: {_format_optional_angle(sample.elevation_rad)}",
            f"Azimuth: {_format_optional_angle(sample.azimuth_rad)}",
            f"Subsat (view): {_format_subsatellite_point(sample)}",
            f"{cn_label}: {_format_optional_db(sample.cn_db)}",
        ]

        if sample.destination_station_name is not None:
            status_lines.extend([
                (
                    "Dest distance: "
                    f"{_format_optional_distance(sample.destination_distance_m)}"
                ),
                (
                    "Dest elevation: "
                    f"{_format_optional_angle(sample.destination_elevation_rad)}"
                ),
                (
                    "Dest azimuth: "
                    f"{_format_optional_angle(sample.destination_azimuth_rad)}"
                ),
            ])

        if sample.link_budget_result is not None:
            status_lines.extend([
                f"FSPL: {_format_optional_db(sample.link_budget_result.fspl_db)}",
                (
                    "Prx: "
                    f"{_format_optional_dbw(sample.link_budget_result.received_power_dbw)}"
                ),
                (
                    "G/T: "
                    f"{sample.link_budget_result.g_over_t_db_per_k:.1f} dB/K"
                ),
                f"Margin: {_format_link_margin(sample.link_budget_result)}",
            ])

        if sample.satellite_link_result is not None:
            interference_lines = []
            if sample.satellite_link_result.uplink_interference_cn_db is not None:
                interference_lines.append(
                    "U interf C/N: "
                    f"{_format_optional_db(sample.satellite_link_result.uplink_interference_cn_db)}"
                )
            if sample.satellite_link_result.downlink_interference_cn_db is not None:
                interference_lines.append(
                    "D interf C/N: "
                    f"{_format_optional_db(sample.satellite_link_result.downlink_interference_cn_db)}"
                )
            if sample.satellite_link_result.intermodulation_cn_db is not None:
                interference_lines.append(
                    "Intermod C/N: "
                    f"{_format_optional_db(sample.satellite_link_result.intermodulation_cn_db)}"
                )
            status_lines.extend(interference_lines)

        status_text.set_text("\n".join(status_lines))
        trace_end = (frame_index % sample_count) + 1
        visible_times = time_minutes[:trace_end]
        elevation_line.set_data(
            visible_times,
            elevation_deg[:trace_end],
        )
        elevation_marker.set_data(
            [time_minutes[trace_end - 1]],
            [elevation_deg[trace_end - 1]],
        )
        if has_destination_angles:
            destination_elevation_line.set_data(
                visible_times,
                destination_elevation_deg[:trace_end],
            )
            destination_elevation_marker.set_data(
                [time_minutes[trace_end - 1]],
                [destination_elevation_deg[trace_end - 1]],
            )
        else:
            destination_elevation_line.set_data([], [])
            destination_elevation_marker.set_data([], [])
        azimuth_line.set_data(
            visible_times,
            azimuth_deg[:trace_end],
        )
        azimuth_marker.set_data(
            [time_minutes[trace_end - 1]],
            [azimuth_deg[trace_end - 1]],
        )
        if has_destination_angles:
            destination_azimuth_line.set_data(
                visible_times,
                destination_azimuth_deg[:trace_end],
            )
            destination_azimuth_marker.set_data(
                [time_minutes[trace_end - 1]],
                [destination_azimuth_deg[trace_end - 1]],
            )
        else:
            destination_azimuth_line.set_data([], [])
            destination_azimuth_marker.set_data([], [])
        cn_line.set_data(
            visible_times,
            cn_db[:trace_end],
        )
        cn_marker.set_data(
            [time_minutes[trace_end - 1]],
            [cn_db[trace_end - 1]],
        )
        received_power_line.set_data(
            visible_times,
            received_power_dbw[:trace_end],
        )
        received_power_marker.set_data(
            [time_minutes[trace_end - 1]],
            [received_power_dbw[trace_end - 1]],
        )

        return (
            satellite_markers,
            tracked_marker,
            station_markers,
            tracked_station_markers,
            subsatellite_marker,
            subsatellite_line,
            link_line,
            destination_link_line,
            status_text,
            elevation_line,
            elevation_marker,
            destination_elevation_line,
            destination_elevation_marker,
            azimuth_line,
            azimuth_marker,
            destination_azimuth_line,
            destination_azimuth_marker,
            cn_line,
            cn_marker,
            received_power_line,
            received_power_marker,
            *land_lines,
        )

    animation = FuncAnimation(
        fig,
        update,
        frames=frame_count,
        interval=interval,
        blit=False,
        cache_frame_data=False,
    )
    update(0)
    fig.subplots_adjust(
        left=0.02,
        right=0.98,
        top=0.94,
        bottom=0.08,
    )

    if show:
        plt.show()

    return fig, (ax, elevation_ax, azimuth_ax, cn_ax, received_power_ax), animation
