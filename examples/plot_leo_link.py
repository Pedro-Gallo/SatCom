import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

os.environ.setdefault("MPLCONFIGDIR", "/tmp/satcom-matplotlib")
os.makedirs(os.environ["MPLCONFIGDIR"], exist_ok=True)

import matplotlib

from geometry.satellite_geometry import (
    azimuth_angle,
    elevation_angle,
    is_visible,
    satellite_distance,
)
from models.ground_station import GroundStation
from models.satellite import Satellite


def deg(value):
    return np.deg2rad(value)


def configure_matplotlib_backend(show_window):
    if show_window:
        matplotlib.use("TkAgg", force=True)
    else:
        matplotlib.use("Agg", force=True)


def build_parser():
    parser = argparse.ArgumentParser(
        description="Plot an example LEO satellite link over a 3D globe."
    )
    parser.add_argument(
        "--save",
        help="Optional output image path, for example /tmp/satcom_leo_link.png"
    )
    parser.add_argument(
        "--no-show",
        action="store_true",
        help="Build the plot without opening an interactive window."
    )
    return parser


def main():
    args = build_parser().parse_args()
    show_window = not args.no_show

    configure_matplotlib_backend(show_window)

    from visualization.globe import plot_satellite_geometry

    station = GroundStation(
        latitude=deg(-15.8),
        longitude=deg(-47.9)
    )
    satellite = Satellite.create_leo(
        latitude=deg(-12.0),
        longitude=deg(-49.0),
        altitude=550e3
    )

    distance_km = satellite_distance(satellite, station) / 1000
    elevation_deg = np.rad2deg(elevation_angle(satellite, station))
    azimuth_deg = np.rad2deg(azimuth_angle(satellite, station))

    print(f"Distance: {distance_km:.1f} km")
    print(f"Elevation: {elevation_deg:.1f} deg")
    print(f"Azimuth: {azimuth_deg:.1f} deg")
    print(f"Visible above 5 deg: {is_visible(satellite, station, deg(5.0))}")

    fig, _ = plot_satellite_geometry(
        station,
        satellite,
        minimum_elevation=deg(5.0),
        show=show_window,
        title="LEO Satellite Geometry"
    )

    if args.save:
        fig.savefig(args.save, dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    main()
