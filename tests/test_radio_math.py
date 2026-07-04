import math

import numpy as np
import pytest

from communications.constants import SPEED_OF_LIGHT
from communications.radio_math import (
    combine_cn_db,
    db_to_linear,
    dbw_to_watts,
    linear_to_db,
    parabolic_antenna_gain_dbi,
    watts_to_dbw,
)


def test_db_linear_conversions():
    assert np.isclose(linear_to_db(100.0), 20.0, atol=1e-12)
    assert np.isclose(db_to_linear(20.0), 100.0, atol=1e-12)


def test_power_conversions():
    assert np.isclose(watts_to_dbw(100.0), 20.0, atol=1e-12)
    assert np.isclose(dbw_to_watts(20.0), 100.0, atol=1e-12)


def test_parabolic_antenna_gain():
    diameter_m = 7.0
    efficiency = 0.5
    frequency_hz = 14.25e9

    expected = 10 * math.log10(
        efficiency
        * (math.pi * diameter_m / (SPEED_OF_LIGHT / frequency_hz)) ** 2
    )

    assert np.isclose(
        parabolic_antenna_gain_dbi(diameter_m, efficiency, frequency_hz),
        expected,
        atol=1e-12,
    )


def test_combine_cn_db():
    cn_total_db = combine_cn_db(26.41, 24.36)
    expected = 10 * math.log10(
        1 / (1 / (10 ** (26.41 / 10)) + 1 / (10 ** (24.36 / 10)))
    )

    assert np.isclose(cn_total_db, expected, atol=1e-12)


def test_radio_math_rejects_invalid_inputs():
    with pytest.raises(ValueError):
        linear_to_db(0.0)

    with pytest.raises(ValueError):
        watts_to_dbw(0.0)

    with pytest.raises(ValueError):
        parabolic_antenna_gain_dbi(
            diameter_m=0.0,
            efficiency=0.5,
            frequency_hz=14.25e9,
        )

    with pytest.raises(ValueError):
        parabolic_antenna_gain_dbi(
            diameter_m=7.0,
            efficiency=1.5,
            frequency_hz=14.25e9,
        )

    with pytest.raises(ValueError):
        parabolic_antenna_gain_dbi(
            diameter_m=7.0,
            efficiency=0.5,
            frequency_hz=0.0,
        )

    with pytest.raises(ValueError):
        combine_cn_db()
