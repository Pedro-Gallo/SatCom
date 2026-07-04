import math

from communications.constants import SPEED_OF_LIGHT


def linear_to_db(value: float) -> float:
    if value <= 0:
        raise ValueError("value must be positive")

    return 10 * math.log10(value)


def db_to_linear(value_db: float) -> float:
    return 10 ** (value_db / 10)


def watts_to_dbw(power_w: float) -> float:
    if power_w <= 0:
        raise ValueError("power_w must be positive")

    return linear_to_db(power_w)


def dbw_to_watts(power_dbw: float) -> float:
    return db_to_linear(power_dbw)


def parabolic_antenna_gain_dbi(
    diameter_m: float,
    efficiency: float,
    frequency_hz: float,
) -> float:
    if diameter_m <= 0:
        raise ValueError("diameter_m must be positive")

    if not 0 < efficiency <= 1:
        raise ValueError("efficiency must be between 0 and 1")

    if frequency_hz <= 0:
        raise ValueError("frequency_hz must be positive")

    wavelength_m = SPEED_OF_LIGHT / frequency_hz
    gain_linear = efficiency * (math.pi * diameter_m / wavelength_m) ** 2

    return linear_to_db(gain_linear)


def combine_cn_db(*cn_values_db: float) -> float:
    if not cn_values_db:
        raise ValueError("at least one C/N value is required")

    inverse_total = sum(1 / db_to_linear(cn_db) for cn_db in cn_values_db)

    return linear_to_db(1 / inverse_total)
