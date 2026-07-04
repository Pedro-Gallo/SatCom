import math

from communications.constants import SPEED_OF_LIGHT


def wavelength_m(frequency_hz: float) -> float:
    if frequency_hz <= 0:
        raise ValueError("frequency_hz must be positive")

    return SPEED_OF_LIGHT / frequency_hz


def free_space_path_loss_db(distance_m: float, frequency_hz: float) -> float:
    """
    Computes FSPL in dB.

    LFS = 20 log10(4 pi d / lambda)
    """

    if distance_m <= 0:
        raise ValueError("distance_m must be positive")

    wavelength = wavelength_m(frequency_hz)

    return 20 * math.log10(4 * math.pi * distance_m / wavelength)


def total_path_loss_db(
    distance_m: float,
    frequency_hz: float,
    atmospheric_loss_db: float = 0.0,
    polarization_loss_db: float = 0.0,
    pointing_loss_db: float = 0.0,
    miscellaneous_loss_db: float = 0.0,
) -> float:
    """
    Computes total one-way path loss as FSPL plus scalar extra losses.
    """

    extra_losses = [
        atmospheric_loss_db,
        polarization_loss_db,
        pointing_loss_db,
        miscellaneous_loss_db,
    ]

    if any(loss < 0 for loss in extra_losses):
        raise ValueError("losses must be non-negative")

    return free_space_path_loss_db(distance_m, frequency_hz) + sum(extra_losses)
