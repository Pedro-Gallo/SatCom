import argparse
from dataclasses import dataclass
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from communications.radio_math import combine_cn_db, watts_to_dbw
from communications.receiver import Receiver
from communications.satellite_link import (
    PathLosses,
    SatelliteLinkResult,
    calculate_satellite_link,
)
from simulation.export import export_rows_csv, export_rows_json


@dataclass(frozen=True)
class BrasilsatB2ExampleResult:
    uplink_frequency_hz: float
    downlink_frequency_hz: float
    bandwidth_hz: float
    bit_rate_bps: float
    uplink_distance_m: float
    downlink_distance_m: float
    uplink_eirp_dbw: float
    downlink_eirp_dbw: float
    uplink_g_over_t_db_per_k: float
    downlink_g_over_t_db_per_k: float
    eb_n0_db: float
    link: SatelliteLinkResult


def calculate_brasilsat_b2_example():
    uplink_frequency_hz = 14e9
    downlink_frequency_hz = 12e9
    bandwidth_hz = 2.5e6
    bit_rate_bps = 8.448e6
    uplink_distance_m = 36_460.8e3
    downlink_distance_m = 38_000e3

    uplink_eirp_dbw = watts_to_dbw(120.0) + 40.0 - 0.5
    uplink_g_over_t_db_per_k = 25.0
    downlink_eirp_dbw = 55.175
    downlink_g_over_t_db_per_k = 23.731

    link = calculate_satellite_link(
        uplink_eirp_dbw=uplink_eirp_dbw,
        downlink_eirp_dbw=downlink_eirp_dbw,
        uplink_distance_m=uplink_distance_m,
        downlink_distance_m=downlink_distance_m,
        uplink_frequency_hz=uplink_frequency_hz,
        downlink_frequency_hz=downlink_frequency_hz,
        bandwidth_hz=bandwidth_hz,
        satellite_receiver=Receiver(
            antenna_gain_dbi=uplink_g_over_t_db_per_k,
            system_noise_temperature_k=1.0,
        ),
        ground_receiver=Receiver(
            antenna_gain_dbi=downlink_g_over_t_db_per_k,
            system_noise_temperature_k=1.0,
        ),
        uplink_losses=PathLosses(atmospheric_loss_db=3.0),
        downlink_losses=PathLosses(atmospheric_loss_db=6.0),
    )
    total_cn_db = combine_cn_db(link.uplink.cn_db, link.downlink.cn_db)
    eb_n0_db = total_cn_db - 10.0 * math.log10(bit_rate_bps / bandwidth_hz)

    return BrasilsatB2ExampleResult(
        uplink_frequency_hz=uplink_frequency_hz,
        downlink_frequency_hz=downlink_frequency_hz,
        bandwidth_hz=bandwidth_hz,
        bit_rate_bps=bit_rate_bps,
        uplink_distance_m=uplink_distance_m,
        downlink_distance_m=downlink_distance_m,
        uplink_eirp_dbw=uplink_eirp_dbw,
        downlink_eirp_dbw=downlink_eirp_dbw,
        uplink_g_over_t_db_per_k=uplink_g_over_t_db_per_k,
        downlink_g_over_t_db_per_k=downlink_g_over_t_db_per_k,
        eb_n0_db=eb_n0_db,
        link=link,
    )


def brasilsat_b2_example_row(result):
    return {
        "example": "brasilsat_b2",
        "uplink_frequency_hz": result.uplink_frequency_hz,
        "downlink_frequency_hz": result.downlink_frequency_hz,
        "bandwidth_hz": result.bandwidth_hz,
        "bit_rate_bps": result.bit_rate_bps,
        "uplink_distance_m": result.uplink_distance_m,
        "downlink_distance_m": result.downlink_distance_m,
        "uplink_eirp_dbw": result.uplink_eirp_dbw,
        "downlink_eirp_dbw": result.downlink_eirp_dbw,
        "uplink_g_over_t_db_per_k": result.uplink_g_over_t_db_per_k,
        "downlink_g_over_t_db_per_k": result.downlink_g_over_t_db_per_k,
        "uplink_cn_db": result.link.uplink.cn_db,
        "downlink_cn_db": result.link.downlink.cn_db,
        "total_cn_db": result.link.total_cn_db,
        "eb_n0_db": result.eb_n0_db,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Compute the BRASILSAT B2 example from Part 4 class slides."
    )
    parser.add_argument("--export-csv", help="Optional CSV output path.")
    parser.add_argument("--export-json", help="Optional JSON output path.")
    args = parser.parse_args()
    result = calculate_brasilsat_b2_example()

    print("BRASILSAT B2 satellite link example")
    print(f"Uplink C/N: {result.link.uplink.cn_db:.3f} dB")
    print(f"Downlink C/N: {result.link.downlink.cn_db:.3f} dB")
    print(f"Total C/N: {result.link.total_cn_db:.3f} dB")
    print(f"Eb/N0: {result.eb_n0_db:.3f} dB")

    row = brasilsat_b2_example_row(result)
    if args.export_csv:
        export_rows_csv([row], args.export_csv)
    if args.export_json:
        export_rows_json(
            [row],
            args.export_json,
            metadata={"example": "brasilsat_b2"},
            summary={
                "total_cn_db": result.link.total_cn_db,
                "eb_n0_db": result.eb_n0_db,
            },
        )


if __name__ == "__main__":
    main()
