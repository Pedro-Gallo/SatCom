import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

os.environ.setdefault("MPLCONFIGDIR", "/tmp/satcom-matplotlib")
os.makedirs(os.environ["MPLCONFIGDIR"], exist_ok=True)

import matplotlib

from geometry.utils import EARTH_RADIUS
from models.ground_station import GroundStation
from models.orbit import KeplerianOrbit


def deg(value):
    return np.deg2rad(value)


def configure_matplotlib_backend(show_window):
    if show_window:
        matplotlib.use("TkAgg", force=True)
    else:
        matplotlib.use("Agg", force=True)


def build_parser():
    parser = argparse.ArgumentParser(
        description="Plot a sampled LEO orbit in ECI."
    )
    parser.add_argument(
        "--save",
        help="Optional output image path, for example /tmp/satcom_leo_orbit.png"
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

    from visualization.globe import plot_orbit_eci

    orbit = KeplerianOrbit(
        semi_major_axis=EARTH_RADIUS + 550e3,
        eccentricity=0.001,
        inclination=deg(53.0),
        raan=deg(25.0),
        argument_of_perigee=deg(40.0),
        true_anomaly_at_epoch=deg(0.0),
    )
    times = np.linspace(0, orbit.period, 240)
    station = GroundStation(
        latitude=deg(-15.8),
        longitude=deg(-47.9)
    )

    print(f"Period: {orbit.period / 60:.1f} min")
    print(f"Mean motion: {orbit.mean_motion:.6f} rad/s")

    fig, _ = plot_orbit_eci(
        orbit,
        times,
        station=station,
        greenwich_sidereal_angle=deg(0.0),
        link_sample_index=0,
        show=show_window,
        title="Sampled LEO Orbit in ECI"
    )

    if args.save:
        fig.savefig(args.save, dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    main()
