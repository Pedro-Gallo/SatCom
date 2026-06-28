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
        description="Animate a LEO satellite moving along its sampled orbit."
    )
    parser.add_argument(
        "--save",
        help="Optional GIF output path, for example /tmp/satcom_leo_orbit.gif"
    )
    parser.add_argument(
        "--no-show",
        action="store_true",
        help="Build the animation without opening an interactive window."
    )
    parser.add_argument(
        "--frames",
        type=int,
        default=120,
        help="Number of animation frames."
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=180,
        help="Delay between animation frames in milliseconds."
    )
    return parser


def main():
    args = build_parser().parse_args()
    show_window = not args.no_show

    configure_matplotlib_backend(show_window)

    from visualization.globe import animate_orbit_link_eci

    orbit = KeplerianOrbit(
        semi_major_axis=EARTH_RADIUS + 550e3,
        eccentricity=0.001,
        inclination=deg(53.0),
        raan=deg(25.0),
        argument_of_perigee=deg(40.0),
        true_anomaly_at_epoch=deg(0.0),
    )
    station = GroundStation(
        latitude=deg(-15.8),
        longitude=deg(-47.9)
    )
    times = np.linspace(0, orbit.period, args.frames)

    print(f"Period: {orbit.period / 60:.1f} min")
    print(f"Frames: {args.frames}")
    print(f"Interval: {args.interval} ms")

    fig, _, animation = animate_orbit_link_eci(
        orbit,
        times,
        station,
        initial_greenwich_sidereal_angle=deg(0.0),
        minimum_elevation=deg(5.0),
        show=show_window,
        interval=args.interval,
        frame_count=args.frames if args.save else None,
        title="Animated LEO Orbit Link"
    )

    if args.save:
        animation.save(
            args.save,
            writer="pillow",
            fps=max(1, round(1000 / args.interval))
        )


if __name__ == "__main__":
    main()
