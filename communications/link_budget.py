from dataclasses import dataclass

from communications.propagation import (
    free_space_path_loss_db,
    total_path_loss_db,
)
from communications.receiver import Receiver


@dataclass(frozen=True)
class LinkBudgetResult:
    eirp_dbw: float
    distance_m: float
    frequency_hz: float
    bandwidth_hz: float
    fspl_db: float
    total_path_loss_db: float
    received_power_dbw: float
    noise_power_dbw: float
    cn_db: float
    g_over_t_db_per_k: float
    margin_db: float | None


def calculate_link_budget(
    eirp_dbw: float,
    distance_m: float,
    frequency_hz: float,
    bandwidth_hz: float,
    receiver: Receiver,
    required_cn_db: float | None = None,
    atmospheric_loss_db: float = 0.0,
    polarization_loss_db: float = 0.0,
    pointing_loss_db: float = 0.0,
    miscellaneous_loss_db: float = 0.0,
) -> LinkBudgetResult:
    """
    Computes a one-way clear-sky thermal-noise link budget.
    """

    fspl_db = free_space_path_loss_db(distance_m, frequency_hz)
    path_loss_db = total_path_loss_db(
        distance_m=distance_m,
        frequency_hz=frequency_hz,
        atmospheric_loss_db=atmospheric_loss_db,
        polarization_loss_db=polarization_loss_db,
        pointing_loss_db=pointing_loss_db,
        miscellaneous_loss_db=miscellaneous_loss_db,
    )

    received_power_dbw = (
        eirp_dbw
        + receiver.antenna_gain_dbi
        - receiver.losses_db
        - path_loss_db
    )
    noise_power_dbw = receiver.noise_power_dbw(bandwidth_hz)
    cn_db = received_power_dbw - noise_power_dbw
    margin_db = None

    if required_cn_db is not None:
        margin_db = cn_db - required_cn_db

    return LinkBudgetResult(
        eirp_dbw=eirp_dbw,
        distance_m=distance_m,
        frequency_hz=frequency_hz,
        bandwidth_hz=bandwidth_hz,
        fspl_db=fspl_db,
        total_path_loss_db=path_loss_db,
        received_power_dbw=received_power_dbw,
        noise_power_dbw=noise_power_dbw,
        cn_db=cn_db,
        g_over_t_db_per_k=receiver.g_over_t_db_per_k,
        margin_db=margin_db,
    )
