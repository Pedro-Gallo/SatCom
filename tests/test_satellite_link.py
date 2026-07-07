import numpy as np

from communications.radio_math import combine_cn_db
from communications.receiver import Receiver
from communications.satellite_link import (
    PathLosses,
    calculate_satellite_link,
)


def test_satellite_link_combines_uplink_and_downlink_cn():
    satellite_receiver = Receiver(
        antenna_gain_dbi=1.6,
        system_noise_temperature_k=1.0,
    )
    ground_receiver = Receiver(
        antenna_gain_dbi=55.85,
        system_noise_temperature_k=160.0,
    )

    result = calculate_satellite_link(
        uplink_eirp_dbw=79.78,
        downlink_eirp_dbw=44.0,
        uplink_distance_m=37_500e3,
        downlink_distance_m=37_500e3,
        uplink_frequency_hz=14.25e9,
        downlink_frequency_hz=11.95e9,
        bandwidth_hz=36e6,
        satellite_receiver=satellite_receiver,
        ground_receiver=ground_receiver,
        required_total_cn_db=15.0,
        uplink_losses=PathLosses(miscellaneous_loss_db=1.0),
        downlink_losses=PathLosses(miscellaneous_loss_db=1.0),
    )

    assert np.isclose(
        result.total_cn_db,
        combine_cn_db(result.uplink.cn_db, result.downlink.cn_db),
        atol=1e-12,
    )
    assert np.isclose(
        result.total_margin_db,
        result.total_cn_db - 15.0,
        atol=1e-12,
    )


def test_satellite_link_combines_interference_and_intermodulation_terms():
    satellite_receiver = Receiver(
        antenna_gain_dbi=1.6,
        system_noise_temperature_k=1.0,
    )
    ground_receiver = Receiver(
        antenna_gain_dbi=55.85,
        system_noise_temperature_k=160.0,
    )

    result = calculate_satellite_link(
        uplink_eirp_dbw=79.78,
        downlink_eirp_dbw=44.0,
        uplink_distance_m=37_500e3,
        downlink_distance_m=37_500e3,
        uplink_frequency_hz=14.25e9,
        downlink_frequency_hz=11.95e9,
        bandwidth_hz=36e6,
        satellite_receiver=satellite_receiver,
        ground_receiver=ground_receiver,
        uplink_interference_cn_db=28.0,
        downlink_interference_cn_db=30.0,
        intermodulation_cn_db=26.0,
    )

    expected = combine_cn_db(
        result.uplink.cn_db,
        result.downlink.cn_db,
        28.0,
        30.0,
        26.0,
    )
    clear_sky = combine_cn_db(result.uplink.cn_db, result.downlink.cn_db)

    assert np.isclose(result.total_cn_db, expected, atol=1e-12)
    assert result.total_cn_db < clear_sky
    assert result.uplink_interference_cn_db == 28.0
    assert result.downlink_interference_cn_db == 30.0
    assert result.intermodulation_cn_db == 26.0


def test_satellite_link_losses_default_to_zero():
    satellite_receiver = Receiver(
        antenna_gain_dbi=1.6,
        system_noise_temperature_k=1.0,
    )
    ground_receiver = Receiver(
        antenna_gain_dbi=55.85,
        system_noise_temperature_k=160.0,
    )

    result = calculate_satellite_link(
        uplink_eirp_dbw=79.78,
        downlink_eirp_dbw=44.0,
        uplink_distance_m=37_500e3,
        downlink_distance_m=37_500e3,
        uplink_frequency_hz=14.25e9,
        downlink_frequency_hz=11.95e9,
        bandwidth_hz=36e6,
        satellite_receiver=satellite_receiver,
        ground_receiver=ground_receiver,
    )

    assert result.uplink.total_path_loss_db == result.uplink.fspl_db
    assert result.downlink.total_path_loss_db == result.downlink.fspl_db
    assert result.total_margin_db is None
