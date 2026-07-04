import math

import numpy as np
import pytest

from communications.constants import BOLTZMANN_CONSTANT
from communications.receiver import Receiver


def test_receiver_g_over_t():
    receiver = Receiver(
        antenna_gain_dbi=35.0,
        system_noise_temperature_k=500.0,
        losses_db=1.5,
    )

    assert np.isclose(
        receiver.g_over_t_db_per_k,
        35.0 - 1.5 - 10 * math.log10(500.0),
        atol=1e-12,
    )


def test_receiver_noise_power():
    receiver = Receiver(
        antenna_gain_dbi=35.0,
        system_noise_temperature_k=500.0,
        losses_db=1.5,
    )
    bandwidth_hz = 36e6

    expected_dbw = (
        10
        * math.log10(
            BOLTZMANN_CONSTANT
            * receiver.system_noise_temperature_k
            * bandwidth_hz
        )
        + receiver.losses_db
    )

    assert np.isclose(
        receiver.noise_power_dbw(bandwidth_hz),
        expected_dbw,
        atol=1e-12,
    )


def test_receiver_rejects_invalid_inputs():
    with pytest.raises(ValueError):
        Receiver(
            antenna_gain_dbi=35.0,
            system_noise_temperature_k=0.0,
        )

    with pytest.raises(ValueError):
        Receiver(
            antenna_gain_dbi=35.0,
            system_noise_temperature_k=500.0,
            losses_db=-1.0,
        )

    receiver = Receiver(
        antenna_gain_dbi=35.0,
        system_noise_temperature_k=500.0,
    )

    with pytest.raises(ValueError):
        receiver.noise_power_dbw(0.0)
