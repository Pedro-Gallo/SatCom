import argparse
import math
import os
import sys

# Look up one directory level to find the project root
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from communications.constants import SPEED_OF_LIGHT
from communications.link_budget import calculate_link_budget
from communications.receiver import Receiver


def db_to_linear(value_db):
    return 10 ** (value_db / 10)


def linear_to_db(value):
    return 10 * math.log10(value)


def watts_to_dbw(power_w):
    return 10 * math.log10(power_w)


def parabolic_antenna_gain_dbi(
    diameter_m,
    efficiency,
    frequency_hz,
):
    wavelength_m = SPEED_OF_LIGHT / frequency_hz
    gain_linear = efficiency * (math.pi * diameter_m / wavelength_m) ** 2

    return linear_to_db(gain_linear)


def combine_cn_db(*cn_values_db):
    inverse_total = sum(1 / db_to_linear(cn_db) for cn_db in cn_values_db)

    return linear_to_db(1 / inverse_total)


def print_link(name, result):
    print(f"{name}:")
    print(f"  EIRP: {result.eirp_dbw:.2f} dBW")
    print(f"  FSPL: {result.fspl_db:.2f} dB")
    print(f"  Total path loss: {result.total_path_loss_db:.2f} dB")
    print(f"  Received power: {result.received_power_dbw:.2f} dBW")
    print(f"  Noise power: {result.noise_power_dbw:.2f} dBW")
    print(f"  G/T: {result.g_over_t_db_per_k:.2f} dB/K")
    print(f"  C/N: {result.cn_db:.2f} dB")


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
    args = parser.parse_args()

    uplink_frequency_hz = 14.25e9
    downlink_frequency_hz = 11.95e9
    gross_bit_rate_bps = 60e6
    bandwidth_bit_duration_product = 0.6
    bandwidth_hz = bandwidth_bit_duration_product * gross_bit_rate_bps

    satellite_g_over_t_db_per_k = 1.6
    transponder_saturation_eirp_dbw = 44.0
    output_backoff_db = 0.1 * args.input_backoff_db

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

    uplink = calculate_link_budget(
        eirp_dbw=uplink_eirp_dbw,
        distance_m=distance_m,
        frequency_hz=uplink_frequency_hz,
        bandwidth_hz=bandwidth_hz,
        receiver=satellite_receiver,
        miscellaneous_loss_db=extra_losses_db,
    )
    downlink = calculate_link_budget(
        eirp_dbw=transponder_saturation_eirp_dbw - output_backoff_db,
        distance_m=distance_m,
        frequency_hz=downlink_frequency_hz,
        bandwidth_hz=bandwidth_hz,
        receiver=ground_receiver,
        miscellaneous_loss_db=extra_losses_db,
    )
    total_cn_db = combine_cn_db(uplink.cn_db, downlink.cn_db)

    print("Ku-band TDMA satellite link example")
    print(f"Uplink frequency: {uplink_frequency_hz / 1e9:.2f} GHz")
    print(f"Downlink frequency: {downlink_frequency_hz / 1e9:.2f} GHz")
    print(f"Gross bit rate: {gross_bit_rate_bps / 1e6:.2f} Mbps")
    print(f"Noise bandwidth: {bandwidth_hz / 1e6:.2f} MHz")
    print(f"Distance: {distance_m / 1e3:.2f} km")
    print(f"Ground TX antenna gain: {uplink_ground_gain_dbi:.2f} dBi")
    print(f"Ground RX antenna gain: {downlink_ground_gain_dbi:.2f} dBi")
    print(f"Input back-off: {args.input_backoff_db:.2f} dB")
    print(f"Output back-off: {output_backoff_db:.2f} dB")
    print()
    print_link("Uplink", uplink)
    print()
    print_link("Downlink", downlink)
    print()
    print(f"Total C/N: {total_cn_db:.2f} dB")


if __name__ == "__main__":
    main()
