import math

import numpy as np
import pytest

from communications.constants import SPEED_OF_LIGHT
from communications.propagation import (
    free_space_path_loss_db,
    total_path_loss_db,
    wavelength_m,
)


def test_wavelength():
    assert np.isclose(
        wavelength_m(20e9),
        SPEED_OF_LIGHT / 20e9,
        atol=1e-12,
    )


def test_free_space_path_loss_class_style_case():
    distance_m = 15_000e3
    frequency_hz = 20e9
    expected = 20 * math.log10(
        4 * math.pi * distance_m * frequency_hz / SPEED_OF_LIGHT
    )

    assert np.isclose(
        free_space_path_loss_db(distance_m, frequency_hz),
        expected,
        atol=1e-9,
    )


def test_total_path_loss_adds_extra_losses():
    distance_m = 15_000e3
    frequency_hz = 20e9

    fspl_db = free_space_path_loss_db(distance_m, frequency_hz)
    total_loss_db = total_path_loss_db(
        distance_m=distance_m,
        frequency_hz=frequency_hz,
        atmospheric_loss_db=0.4,
        polarization_loss_db=0.7,
        pointing_loss_db=0.2,
        miscellaneous_loss_db=1.0,
    )

    assert np.isclose(total_loss_db, fspl_db + 2.3, atol=1e-12)


def test_free_space_path_loss_rejects_invalid_inputs():
    with pytest.raises(ValueError):
        free_space_path_loss_db(0.0, 20e9)

    with pytest.raises(ValueError):
        free_space_path_loss_db(15_000e3, 0.0)


def test_total_path_loss_rejects_negative_losses():
    with pytest.raises(ValueError):
        total_path_loss_db(
            distance_m=15_000e3,
            frequency_hz=20e9,
            atmospheric_loss_db=-0.1,
        )
