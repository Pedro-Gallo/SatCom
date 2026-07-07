import argparse
from dataclasses import dataclass
import os
import sys

# Look up one directory level to find the project root
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from communications.radio_math import (
    parabolic_antenna_gain_dbi,
    watts_to_dbw,
)
from communications.receiver import Receiver
from communications.satellite_link import (
    PathLosses,
    SatelliteLinkResult,
    calculate_satellite_link,
)
from simulation.export import export_rows_csv, export_rows_json


@dataclass(frozen=True)
class KuTdmaExampleResult:
    uplink_frequency_hz: float
    downlink_frequency_hz: float
    gross_bit_rate_bps: float
    bandwidth_hz: float
    distance_m: float
    uplink_ground_gain_dbi: float
    downlink_ground_gain_dbi: float
    input_backoff_db: float
    output_backoff_db: float
    link: SatelliteLinkResult


def print_link(name, result):
    print(f"{name}:")
    print(f"  EIRP: {result.eirp_dbw:.2f} dBW")
    print(f"  FSPL: {result.fspl_db:.2f} dB")
    print(f"  Total path loss: {result.total_path_loss_db:.2f} dB")
    print(f"  Received power: {result.received_power_dbw:.2f} dBW")
    print(f"  Noise power: {result.noise_power_dbw:.2f} dBW")
    print(f"  G/T: {result.g_over_t_db_per_k:.2f} dB/K")
    print(f"  C/N: {result.cn_db:.2f} dB")


def calculate_ku_tdma_example(input_backoff_db=0.0):
    uplink_frequency_hz = 14.25e9
    downlink_frequency_hz = 11.95e9
    gross_bit_rate_bps = 60e6
    bandwidth_bit_duration_product = 0.6
    bandwidth_hz = bandwidth_bit_duration_product * gross_bit_rate_bps

    satellite_g_over_t_db_per_k = 1.6
    transponder_saturation_eirp_dbw = 44.0
    output_backoff_db = 0.1 * input_backoff_db

    earth_station_diameter_m = 7.0
    earth_station_efficiency = 0.50
    earth_station_power_w = 174.0
    distance_m = 37_500e3
    extra_losses_db = 1.0
    ground_receiver_temperature_k = 160.0

    uplink_ground_gain_dbi = parabolic_antenna_gain_dbi(
        diameter_m=earth_station_diameter_m,
        efficiency=earth_station_efficiency,
        frequency_hz=uplink_frequency_hz,
    )
    downlink_ground_gain_dbi = parabolic_antenna_gain_dbi(
        diameter_m=earth_station_diameter_m,
        efficiency=earth_station_efficiency,
        frequency_hz=downlink_frequency_hz,
    )

    uplink_eirp_dbw = watts_to_dbw(earth_station_power_w) + uplink_ground_gain_dbi

    # A receiver with T=1 K and gain equal to G/T represents the satellite
    # figure of merit directly in the standard C/N equation.
    satellite_receiver = Receiver(
        antenna_gain_dbi=satellite_g_over_t_db_per_k,
        system_noise_temperature_k=1.0,
    )
    ground_receiver = Receiver(
        antenna_gain_dbi=downlink_ground_gain_dbi,
        system_noise_temperature_k=ground_receiver_temperature_k,
    )

    link = calculate_satellite_link(
        uplink_eirp_dbw=uplink_eirp_dbw,
        downlink_eirp_dbw=transponder_saturation_eirp_dbw - output_backoff_db,
        uplink_distance_m=distance_m,
        downlink_distance_m=distance_m,
        uplink_frequency_hz=uplink_frequency_hz,
        downlink_frequency_hz=downlink_frequency_hz,
        bandwidth_hz=bandwidth_hz,
        satellite_receiver=satellite_receiver,
        ground_receiver=ground_receiver,
        uplink_losses=PathLosses(miscellaneous_loss_db=extra_losses_db),
        downlink_losses=PathLosses(miscellaneous_loss_db=extra_losses_db),
    )

    return KuTdmaExampleResult(
        uplink_frequency_hz=uplink_frequency_hz,
        downlink_frequency_hz=downlink_frequency_hz,
        gross_bit_rate_bps=gross_bit_rate_bps,
        bandwidth_hz=bandwidth_hz,
        distance_m=distance_m,
        uplink_ground_gain_dbi=uplink_ground_gain_dbi,
        downlink_ground_gain_dbi=downlink_ground_gain_dbi,
        input_backoff_db=input_backoff_db,
        output_backoff_db=output_backoff_db,
        link=link,
    )


def ku_tdma_example_row(result):
    return {
        "example": "ku_tdma",
        "uplink_frequency_hz": result.uplink_frequency_hz,
        "downlink_frequency_hz": result.downlink_frequency_hz,
        "gross_bit_rate_bps": result.gross_bit_rate_bps,
        "bandwidth_hz": result.bandwidth_hz,
        "distance_m": result.distance_m,
        "uplink_ground_gain_dbi": result.uplink_ground_gain_dbi,
        "downlink_ground_gain_dbi": result.downlink_ground_gain_dbi,
        "input_backoff_db": result.input_backoff_db,
        "output_backoff_db": result.output_backoff_db,
        "uplink_cn_db": result.link.uplink.cn_db,
        "downlink_cn_db": result.link.downlink.cn_db,
        "total_cn_db": result.link.total_cn_db,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Compute the Ku-band TDMA example from the class slides."
    )
    parser.add_argument(
        "--input-backoff-db",
        type=float,
        default=0.0,
        help="Transponder TWTA input back-off in dB.",
    )
    parser.add_argument("--export-csv", help="Optional CSV output path.")
    parser.add_argument("--export-json", help="Optional JSON output path.")
    args = parser.parse_args()
    result = calculate_ku_tdma_example(
        input_backoff_db=args.input_backoff_db,
    )

    print("Ku-band TDMA satellite link example")
    print(f"Uplink frequency: {result.uplink_frequency_hz / 1e9:.2f} GHz")
    print(f"Downlink frequency: {result.downlink_frequency_hz / 1e9:.2f} GHz")
    print(f"Gross bit rate: {result.gross_bit_rate_bps / 1e6:.2f} Mbps")
    print(f"Noise bandwidth: {result.bandwidth_hz / 1e6:.2f} MHz")
    print(f"Distance: {result.distance_m / 1e3:.2f} km")
    print(f"Ground TX antenna gain: {result.uplink_ground_gain_dbi:.2f} dBi")
    print(f"Ground RX antenna gain: {result.downlink_ground_gain_dbi:.2f} dBi")
    print(f"Input back-off: {result.input_backoff_db:.2f} dB")
    print(f"Output back-off: {result.output_backoff_db:.2f} dB")
    print()
    print_link("Uplink", result.link.uplink)
    print()
    print_link("Downlink", result.link.downlink)
    print()
    print(f"Total C/N: {result.link.total_cn_db:.2f} dB")

    row = ku_tdma_example_row(result)
    if args.export_csv:
        export_rows_csv([row], args.export_csv)
    if args.export_json:
        export_rows_json(
            [row],
            args.export_json,
            metadata={"example": "ku_tdma"},
            summary={"total_cn_db": result.link.total_cn_db},
        )


if __name__ == "__main__":
    main()
