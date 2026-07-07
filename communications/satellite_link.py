from dataclasses import dataclass

from communications.link_budget import (
    LinkBudgetResult,
    calculate_link_budget,
)
from communications.radio_math import combine_cn_db
from communications.receiver import Receiver


@dataclass(frozen=True)
class PathLosses:
    atmospheric_loss_db: float = 0.0
    polarization_loss_db: float = 0.0
    pointing_loss_db: float = 0.0
    miscellaneous_loss_db: float = 0.0


@dataclass(frozen=True)
class SatelliteLinkResult:
    uplink: LinkBudgetResult
    downlink: LinkBudgetResult
    total_cn_db: float
    total_margin_db: float | None
    uplink_interference_cn_db: float | None = None
    downlink_interference_cn_db: float | None = None
    intermodulation_cn_db: float | None = None


def calculate_satellite_link(
    uplink_eirp_dbw: float,
    downlink_eirp_dbw: float,
    uplink_distance_m: float,
    downlink_distance_m: float,
    uplink_frequency_hz: float,
    downlink_frequency_hz: float,
    bandwidth_hz: float,
    satellite_receiver: Receiver,
    ground_receiver: Receiver,
    required_total_cn_db: float | None = None,
    uplink_losses: PathLosses | None = None,
    downlink_losses: PathLosses | None = None,
    uplink_interference_cn_db: float | None = None,
    downlink_interference_cn_db: float | None = None,
    intermodulation_cn_db: float | None = None,
) -> SatelliteLinkResult:
    """
    Computes a bent-pipe satellite link from uplink and downlink budgets.
    """

    uplink_losses = uplink_losses or PathLosses()
    downlink_losses = downlink_losses or PathLosses()

    uplink = calculate_link_budget(
        eirp_dbw=uplink_eirp_dbw,
        distance_m=uplink_distance_m,
        frequency_hz=uplink_frequency_hz,
        bandwidth_hz=bandwidth_hz,
        receiver=satellite_receiver,
        atmospheric_loss_db=uplink_losses.atmospheric_loss_db,
        polarization_loss_db=uplink_losses.polarization_loss_db,
        pointing_loss_db=uplink_losses.pointing_loss_db,
        miscellaneous_loss_db=uplink_losses.miscellaneous_loss_db,
    )
    downlink = calculate_link_budget(
        eirp_dbw=downlink_eirp_dbw,
        distance_m=downlink_distance_m,
        frequency_hz=downlink_frequency_hz,
        bandwidth_hz=bandwidth_hz,
        receiver=ground_receiver,
        atmospheric_loss_db=downlink_losses.atmospheric_loss_db,
        polarization_loss_db=downlink_losses.polarization_loss_db,
        pointing_loss_db=downlink_losses.pointing_loss_db,
        miscellaneous_loss_db=downlink_losses.miscellaneous_loss_db,
    )
    cn_terms = [
        uplink.cn_db,
        downlink.cn_db,
        uplink_interference_cn_db,
        downlink_interference_cn_db,
        intermodulation_cn_db,
    ]
    total_cn_db = combine_cn_db(
        *(cn_db for cn_db in cn_terms if cn_db is not None)
    )
    total_margin_db = None

    if required_total_cn_db is not None:
        total_margin_db = total_cn_db - required_total_cn_db

    return SatelliteLinkResult(
        uplink=uplink,
        downlink=downlink,
        total_cn_db=total_cn_db,
        total_margin_db=total_margin_db,
        uplink_interference_cn_db=uplink_interference_cn_db,
        downlink_interference_cn_db=downlink_interference_cn_db,
        intermodulation_cn_db=intermodulation_cn_db,
    )
