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
    STATION_TO_STATION_BEST_SATELLITE,
    SatelliteLinkBudgetConfig,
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
            "Animate a fixed ground-station hop through the best visible satellite."
        )
    )
    parser.add_argument(
        "--source-station",
        default="Brasilia",
        help="Name of the source ground station."
    )
    parser.add_argument(
        "--destination-station",
        default="Washington DC",
        help="Name of the destination ground station."
    )
    parser.add_argument(
        "--save",
        help="Optional GIF output path, for example /tmp/satcom_station_hop.gif"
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
    parser.add_argument(
        "--uplink-interference-cn",
        type=float,
        default=None,
        help="Optional uplink interference C/N term in dB."
    )
    parser.add_argument(
        "--downlink-interference-cn",
        type=float,
        default=None,
        help="Optional downlink interference C/N term in dB."
    )
    parser.add_argument(
        "--intermodulation-cn",
        type=float,
        default=None,
        help="Optional intermodulation C/N term in dB."
    )
    parser.add_argument("--export-csv", help="Optional CSV telemetry output path.")
    parser.add_argument("--export-json", help="Optional JSON telemetry output path.")
    return parser


def build_station_to_station_samples(
    frame_count,
    source_station_name="Brasilia",
    destination_station_name="Washington DC",
    duration_minutes=None,
    uplink_interference_cn_db=None,
    downlink_interference_cn_db=None,
    intermodulation_cn_db=None,
):
    scenario = build_example_scenario()
    reference_satellite = scenario.constellation.satellites[0]
    duration_s = (
        duration_minutes * 60
        if duration_minutes is not None
        else reference_satellite.orbit.period
    )
    times = np.linspace(0, duration_s, frame_count)
    satellite_link_budget_config = SatelliteLinkBudgetConfig(
        uplink_eirp_dbw=54.0,
        downlink_eirp_dbw=50.0,
        uplink_frequency_hz=14e9,
        downlink_frequency_hz=12e9,
        bandwidth_hz=36e6,
        satellite_receiver=Receiver(
            antenna_gain_dbi=30.0,
            system_noise_temperature_k=500.0,
            losses_db=1.0,
        ),
        ground_receiver=Receiver(
            antenna_gain_dbi=38.0,
            system_noise_temperature_k=500.0,
            losses_db=1.0,
        ),
        uplink_losses=PathLosses(miscellaneous_loss_db=1.0),
        downlink_losses=PathLosses(miscellaneous_loss_db=1.0),
        uplink_interference_cn_db=uplink_interference_cn_db,
        downlink_interference_cn_db=downlink_interference_cn_db,
        intermodulation_cn_db=intermodulation_cn_db,
    )

    return simulate_link_selection(
        scenario=scenario,
        times=times,
        minimum_elevation=deg(5.0),
        selection_mode=STATION_TO_STATION_BEST_SATELLITE,
        source_station_name=source_station_name,
        destination_station_name=destination_station_name,
        satellite_link_budget_config=satellite_link_budget_config,
    )


def main():
    args = build_parser().parse_args()
    show_window = not args.no_show

    configure_matplotlib_backend(show_window)

    from visualization.globe import animate_constellation_links

    samples = build_station_to_station_samples(
        frame_count=args.frames,
        source_station_name=args.source_station,
        destination_station_name=args.destination_station,
        duration_minutes=args.duration_min,
        uplink_interference_cn_db=args.uplink_interference_cn,
        downlink_interference_cn_db=args.downlink_interference_cn,
        intermodulation_cn_db=args.intermodulation_cn,
    )

    print(f"Frames: {args.frames}")
    if args.duration_min is not None:
        print(f"Duration: {args.duration_min:.2f} min")
    print(f"Interval: {args.interval} ms")
    print(f"Source station: {args.source_station}")
    print(f"Destination station: {args.destination_station}")
    if args.export_csv:
        export_link_samples_csv(samples, args.export_csv)
    if args.export_json:
        export_link_samples_json(
            samples,
            args.export_json,
            metadata={"example": "animate_station_to_station_link"},
        )
    if not show_window and not args.save:
        return

    _, _, animation = animate_constellation_links(
        samples=samples,
        show=show_window,
        interval=args.interval,
        frame_count=args.frames if args.save else None,
        title="Ground Station Hop via Best Satellite",
    )

    if args.save:
        animation.save(
            args.save,
            writer="pillow",
            fps=max(1, round(1000 / args.interval))
        )


if __name__ == "__main__":
    main()
