import math

import numpy as np

from communications.constants import (
    BOLTZMANN_CONSTANT,
    SPEED_OF_LIGHT,
)
from communications.link_budget import calculate_link_budget
from communications.receiver import Receiver
from geometry.satellite_geometry import satellite_distance
from models.ground_station import GroundStation
from models.satellite import Satellite


def test_link_budget_class_style_friis_case():
    receiver = Receiver(
        antenna_gain_dbi=35.0,
        system_noise_temperature_k=500.0,
        losses_db=1.0,
    )

    result = calculate_link_budget(
        eirp_dbw=55.0,
        distance_m=15_000e3,
        frequency_hz=20e9,
        bandwidth_hz=36e6,
        receiver=receiver,
        required_cn_db=12.0,
        atmospheric_loss_db=0.5,
        polarization_loss_db=0.3,
        pointing_loss_db=0.2,
    )

    fspl_db = 20 * math.log10(
        4 * math.pi * result.distance_m * result.frequency_hz / SPEED_OF_LIGHT
    )
    path_loss_db = fspl_db + 1.0
    received_power_dbw = 55.0 + 35.0 - 1.0 - path_loss_db
    noise_power_dbw = (
        10 * math.log10(BOLTZMANN_CONSTANT * 500.0 * 36e6)
        + 1.0
    )
    cn_db = received_power_dbw - noise_power_dbw

    assert np.isclose(result.fspl_db, fspl_db, atol=1e-12)
    assert np.isclose(result.total_path_loss_db, path_loss_db, atol=1e-12)
    assert np.isclose(result.received_power_dbw, received_power_dbw, atol=1e-12)
    assert np.isclose(result.noise_power_dbw, noise_power_dbw, atol=1e-12)
    assert np.isclose(result.cn_db, cn_db, atol=1e-12)
    assert np.isclose(result.margin_db, cn_db - 12.0, atol=1e-12)


def test_link_budget_geo_geometry_case():
    station = GroundStation(
        latitude=math.radians(38.9072),
        longitude=math.radians(-77.0369),
    )
    satellite = Satellite.create_geo(
        longitude=math.radians(-134.0),
    )
    distance_m = satellite_distance(satellite, station)
    receiver = Receiver(
        antenna_gain_dbi=42.0,
        system_noise_temperature_k=650.0,
        losses_db=0.8,
    )

    result = calculate_link_budget(
        eirp_dbw=58.0,
        distance_m=distance_m,
        frequency_hz=12e9,
        bandwidth_hz=36e6,
        receiver=receiver,
        required_cn_db=10.0,
        atmospheric_loss_db=0.5,
        polarization_loss_db=0.3,
        pointing_loss_db=0.2,
        miscellaneous_loss_db=0.5,
    )

    assert result.distance_m == distance_m
    assert result.fspl_db > 200.0
    assert result.received_power_dbw < 0.0
    assert np.isclose(result.margin_db, result.cn_db - 10.0, atol=1e-12)


def test_link_budget_margin_is_optional():
    receiver = Receiver(
        antenna_gain_dbi=35.0,
        system_noise_temperature_k=500.0,
    )

    result = calculate_link_budget(
        eirp_dbw=55.0,
        distance_m=15_000e3,
        frequency_hz=20e9,
        bandwidth_hz=36e6,
        receiver=receiver,
    )

    assert result.margin_db is None
