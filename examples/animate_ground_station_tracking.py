import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

os.environ.setdefault("MPLCONFIGDIR", "/tmp/satcom-matplotlib")
os.makedirs(os.environ["MPLCONFIGDIR"], exist_ok=True)

import matplotlib

from communications.receiver import Receiver
from communications.satellite_link import PathLosses
from simulation import (
    LinkBudgetConfig,
    STATION_TO_BEST_SATELLITE,
    build_example_scenario,
    export_link_samples_csv,
    export_link_samples_json,
    simulate_link_selection,
)


def deg(value):
    return np.deg2rad(value)


def configure_matplotlib_backend(show_window):
    if show_window:
        matplotlib.use("TkAgg", force=True)
    else:
        matplotlib.use("Agg", force=True)


def build_parser():
    parser = argparse.ArgumentParser(
        description=(
            "Animate a fixed ground station tracking the best visible satellite."
        )
    )
    parser.add_argument(
        "--tracked-station",
        default="Brasilia",
        help="Name of the ground station to track."
    )
    parser.add_argument(
        "--save",
        help="Optional GIF output path, for example /tmp/satcom_station.gif"
    )
    parser.add_argument(
        "--no-show",
        action="store_true",
        help="Build the animation without opening an interactive window."
    )
    parser.add_argument(
        "--frames",
        type=int,
        default=500,
        help="Number of animation frames."
    )
    parser.add_argument(
        "--duration-min",
        type=float,
        default=None,
        help="Simulation duration in minutes. Defaults to one reference orbit."
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=180,
        help="Delay between animation frames in milliseconds."
    )
    parser.add_argument("--export-csv", help="Optional CSV telemetry output path.")
    parser.add_argument("--export-json", help="Optional JSON telemetry output path.")
    return parser


def build_ground_station_tracking_samples(
    frame_count,
    tracked_station_name="Brasilia",
    duration_minutes=None,
):
    scenario = build_example_scenario()
    reference_satellite = scenario.constellation.satellites[0]
    duration_s = (
        duration_minutes * 60
        if duration_minutes is not None
        else reference_satellite.orbit.period
    )
    times = np.linspace(0, duration_s, frame_count)
    link_budget_config = LinkBudgetConfig(
        eirp_dbw=44.0,
        frequency_hz=12e9,
        bandwidth_hz=36e6,
        receiver=Receiver(
            antenna_gain_dbi=35.0,
            system_noise_temperature_k=500.0,
        ),
        path_losses=PathLosses(miscellaneous_loss_db=1.0),
    )

    return simulate_link_selection(
        scenario=scenario,
        times=times,
        minimum_elevation=deg(5.0),
        selection_mode=STATION_TO_BEST_SATELLITE,
        tracked_station_name=tracked_station_name,
        link_budget_config=link_budget_config,
    )


def main():
    args = build_parser().parse_args()
    show_window = not args.no_show

    configure_matplotlib_backend(show_window)

    from visualization.globe import animate_constellation_links

    samples = build_ground_station_tracking_samples(
        frame_count=args.frames,
        tracked_station_name=args.tracked_station,
        duration_minutes=args.duration_min,
    )

    print(f"Frames: {args.frames}")
    if args.duration_min is not None:
        print(f"Duration: {args.duration_min:.2f} min")
    print(f"Interval: {args.interval} ms")
    print(f"Tracked station: {args.tracked_station}")
    if args.export_csv:
        export_link_samples_csv(samples, args.export_csv)
    if args.export_json:
        export_link_samples_json(
            samples,
            args.export_json,
            metadata={"example": "animate_ground_station_tracking"},
        )
    if not show_window and not args.save:
        return

    _, _, animation = animate_constellation_links(
        samples=samples,
        show=show_window,
        interval=args.interval,
        frame_count=args.frames if args.save else None,
        title="Ground Station Best-Satellite Tracking",
    )

    if args.save:
        animation.save(
            args.save,
            writer="pillow",
            fps=max(1, round(1000 / args.interval))
        )


if __name__ == "__main__":
    main()
