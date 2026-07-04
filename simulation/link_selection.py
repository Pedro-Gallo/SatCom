from dataclasses import dataclass

import numpy as np

from communications.link_budget import LinkBudgetResult, calculate_link_budget
from communications.receiver import Receiver
from communications.satellite_link import PathLosses
from geometry.coordinates import ground_station_to_cartesian
from geometry.orbital_coordinates import ecef_to_eci
from geometry.utils import EARTH_ROTATION_RATE
from simulation.scenario import SimulationScenario


@dataclass(frozen=True)
class LinkBudgetConfig:
    eirp_dbw: float
    frequency_hz: float
    bandwidth_hz: float
    receiver: Receiver
    path_losses: PathLosses = PathLosses()


@dataclass(frozen=True)
class LinkSample:
    time: float
    tracked_satellite_name: str
    satellite_positions_eci: dict[str, np.ndarray]
    station_positions_eci: dict[str, np.ndarray]
    selected_station_name: str | None
    distance_m: float | None
    elevation_rad: float | None
    visible: bool
    cn_db: float | None
    link_budget_result: LinkBudgetResult | None


def _elevation_from_positions(satellite_position, station_position):
    station_to_satellite = satellite_position - station_position
    station_to_satellite_unit = (
        station_to_satellite / np.linalg.norm(station_to_satellite)
    )
    local_up_unit = station_position / np.linalg.norm(station_position)

    return np.arcsin(
        np.clip(
            np.dot(station_to_satellite_unit, local_up_unit),
            -1.0,
            1.0,
        )
    )


def _station_positions_at_time(
    scenario: SimulationScenario,
    time: float,
    start_time: float,
    initial_greenwich_sidereal_angle: float,
    earth_rotation_rate: float,
):
    greenwich_sidereal_angle = (
        initial_greenwich_sidereal_angle
        + earth_rotation_rate * (time - start_time)
    )

    return {
        station.name: ecef_to_eci(
            ground_station_to_cartesian(station.ground_station),
            greenwich_sidereal_angle=greenwich_sidereal_angle,
        )
        for station in scenario.ground_network.stations
    }


def _satellite_positions_at_time(scenario: SimulationScenario, time: float):
    return {
        satellite.name: satellite.orbit.state_at_time(time)["position_eci"]
        for satellite in scenario.constellation.satellites
    }


def simulate_tracked_satellite_links(
    scenario: SimulationScenario,
    times,
    tracked_satellite_name: str,
    minimum_elevation: float,
    link_budget_config: LinkBudgetConfig | None = None,
    initial_greenwich_sidereal_angle: float = 0.0,
    earth_rotation_rate: float = EARTH_ROTATION_RATE,
) -> list[LinkSample]:
    times = np.asarray(times, dtype=float)
    if len(times) == 0:
        raise ValueError("times must not be empty")

    scenario.constellation.get(tracked_satellite_name)
    start_time = times[0]
    samples = []

    for time in times:
        satellite_positions = _satellite_positions_at_time(scenario, time)
        station_positions = _station_positions_at_time(
            scenario=scenario,
            time=time,
            start_time=start_time,
            initial_greenwich_sidereal_angle=initial_greenwich_sidereal_angle,
            earth_rotation_rate=earth_rotation_rate,
        )
        tracked_position = satellite_positions[tracked_satellite_name]
        candidates = []

        for station_name, station_position in station_positions.items():
            distance_m = np.linalg.norm(tracked_position - station_position)
            elevation_rad = _elevation_from_positions(
                tracked_position,
                station_position,
            )

            if elevation_rad >= minimum_elevation:
                candidates.append((distance_m, elevation_rad, station_name))

        if not candidates:
            samples.append(
                LinkSample(
                    time=float(time),
                    tracked_satellite_name=tracked_satellite_name,
                    satellite_positions_eci=satellite_positions,
                    station_positions_eci=station_positions,
                    selected_station_name=None,
                    distance_m=None,
                    elevation_rad=None,
                    visible=False,
                    cn_db=None,
                    link_budget_result=None,
                )
            )
            continue

        distance_m, elevation_rad, station_name = min(
            candidates,
            key=lambda candidate: candidate[0],
        )
        link_budget_result = None
        cn_db = None

        if link_budget_config is not None:
            link_budget_result = calculate_link_budget(
                eirp_dbw=link_budget_config.eirp_dbw,
                distance_m=distance_m,
                frequency_hz=link_budget_config.frequency_hz,
                bandwidth_hz=link_budget_config.bandwidth_hz,
                receiver=link_budget_config.receiver,
                atmospheric_loss_db=(
                    link_budget_config.path_losses.atmospheric_loss_db
                ),
                polarization_loss_db=(
                    link_budget_config.path_losses.polarization_loss_db
                ),
                pointing_loss_db=link_budget_config.path_losses.pointing_loss_db,
                miscellaneous_loss_db=(
                    link_budget_config.path_losses.miscellaneous_loss_db
                ),
            )
            cn_db = link_budget_result.cn_db

        samples.append(
            LinkSample(
                time=float(time),
                tracked_satellite_name=tracked_satellite_name,
                satellite_positions_eci=satellite_positions,
                station_positions_eci=station_positions,
                selected_station_name=station_name,
                distance_m=float(distance_m),
                elevation_rad=float(elevation_rad),
                visible=True,
                cn_db=cn_db,
                link_budget_result=link_budget_result,
            )
        )

    return samples
