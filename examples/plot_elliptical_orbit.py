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
        description="Plot an elliptical orbit around Earth."
    )
    parser.add_argument(
        "--save",
        help="Optional image output path, for example /tmp/satcom_elliptical.png"
    )
    parser.add_argument(
        "--no-show",
        action="store_true",
        help="Build the plot without opening an interactive window."
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=240,
        help="Number of orbit samples."
    )
    return parser


def build_elliptical_orbit():
    return KeplerianOrbit(
        semi_major_axis=EARTH_RADIUS + 1200e3,
        eccentricity=0.18,
        inclination=deg(58.0),
        raan=deg(30.0),
        argument_of_perigee=deg(80.0),
        true_anomaly_at_epoch=deg(0.0),
    )


def main():
    args = build_parser().parse_args()
    show_window = not args.no_show

    configure_matplotlib_backend(show_window)

    import matplotlib.pyplot as plt
    from visualization.globe import plot_orbit_eci

    orbit = build_elliptical_orbit()
    station = GroundStation(
        latitude=deg(-15.8),
        longitude=deg(-47.9),
    )
    times = np.linspace(0, orbit.period, args.samples)

    print(f"Eccentricity: {orbit.eccentricity:.2f}")
    print(f"Period: {orbit.period / 60:.1f} min")
    print(f"Samples: {args.samples}")

    fig, _ = plot_orbit_eci(
        orbit,
        times,
        station=station,
        link_sample_index=0,
        show=show_window,
        title="Elliptical Orbit in ECI",
    )

    if args.save:
        fig.savefig(args.save, dpi=160, bbox_inches="tight")
        plt.close(fig)


if __name__ == "__main__":
    main()
