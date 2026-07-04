import argparse
import math
import os
import sys

# Look up one directory level to find the project root
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from communications.components.amplifier import Amplifier
from communications.components.antenna import Antenna
from communications.components.filter import Filter
from communications.components.modulator import Modulator
from communications.link_budget import calculate_link_budget
from communications.receiver import Receiver
from communications.transmitter import Transmitter
from geometry.satellite_geometry import elevation_angle, satellite_distance
from models.ground_station import GroundStation
from models.satellite import Satellite


def format_db(value):
    if value is None:
        return "N/A"

    return f"{value:.2f} dB"


def main():
    parser = argparse.ArgumentParser(
        description="Compute a one-way GEO link budget example."
    )
    parser.add_argument(
        "--frequency-ghz",
        type=float,
        default=12.0,
        help="Carrier frequency in GHz.",
    )
    parser.add_argument(
        "--bandwidth-mhz",
        type=float,
        default=36.0,
        help="Noise bandwidth in MHz.",
    )
    parser.add_argument(
        "--required-cn-db",
        type=float,
        default=10.0,
        help="Required C/N in dB.",
    )
    args = parser.parse_args()

    station = GroundStation(
        latitude=math.radians(38.9072),
        longitude=math.radians(-77.0369),
    )
    satellite = Satellite.create_geo(
        longitude=math.radians(-134.0),
    )

    transmitter = Transmitter(
        components=[
            Filter(loss_db=1.0),
            Amplifier(gain_db=25.0),
            Modulator(loss_db=2.0),
            Amplifier(gain_db=20.0),
            Filter(loss_db=0.5),
        ],
        antenna=Antenna(gain_dbi=42.0),
    )
    eirp_signal = transmitter.transmit(input_power_dbw=10.0)

    receiver = Receiver(
        antenna_gain_dbi=38.0,
        system_noise_temperature_k=650.0,
        losses_db=1.0,
    )

    distance_m = satellite_distance(satellite, station)
    result = calculate_link_budget(
        eirp_dbw=eirp_signal.power_dbw,
        distance_m=distance_m,
        frequency_hz=args.frequency_ghz * 1e9,
        bandwidth_hz=args.bandwidth_mhz * 1e6,
        receiver=receiver,
        required_cn_db=args.required_cn_db,
        atmospheric_loss_db=0.5,
        polarization_loss_db=0.3,
        pointing_loss_db=0.2,
        miscellaneous_loss_db=0.5,
    )

    print("Washington DC to GEO 134 W link budget")
    print(f"Distance: {result.distance_m / 1e3:.2f} km")
    print(f"Elevation: {math.degrees(elevation_angle(satellite, station)):.2f} deg")
    print(f"Frequency: {result.frequency_hz / 1e9:.2f} GHz")
    print(f"Bandwidth: {result.bandwidth_hz / 1e6:.2f} MHz")
    print(f"EIRP: {result.eirp_dbw:.2f} dBW")
    print(f"FSPL: {result.fspl_db:.2f} dB")
    print(f"Total path loss: {result.total_path_loss_db:.2f} dB")
    print(f"Received power: {result.received_power_dbw:.2f} dBW")
    print(f"Noise power: {result.noise_power_dbw:.2f} dBW")
    print(f"G/T: {result.g_over_t_db_per_k:.2f} dB/K")
    print(f"C/N: {result.cn_db:.2f} dB")
    print(f"Link margin: {format_db(result.margin_db)}")


if __name__ == "__main__":
    main()
