from dataclasses import dataclass

import numpy as np

from communications.link_budget import LinkBudgetResult, calculate_link_budget
from communications.receiver import Receiver
from communications.satellite_link import (
    PathLosses,
    SatelliteLinkResult,
    calculate_satellite_link,
)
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
class SatelliteLinkBudgetConfig:
    uplink_eirp_dbw: float
    downlink_eirp_dbw: float
    uplink_frequency_hz: float
    downlink_frequency_hz: float
    bandwidth_hz: float
    satellite_receiver: Receiver
    ground_receiver: Receiver
    required_total_cn_db: float | None = None
    uplink_losses: PathLosses = PathLosses()
    downlink_losses: PathLosses = PathLosses()
    uplink_interference_cn_db: float | None = None
    downlink_interference_cn_db: float | None = None
    intermodulation_cn_db: float | None = None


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
    selection_mode: str = "satellite_to_best_station"
    selected_satellite_name: str | None = None
    tracked_station_name: str | None = None
    source_station_name: str | None = None
    destination_station_name: str | None = None
    destination_distance_m: float | None = None
    destination_elevation_rad: float | None = None
    azimuth_rad: float | None = None
    destination_azimuth_rad: float | None = None
    subsatellite_latitude_rad: float | None = None
    subsatellite_longitude_rad: float | None = None
    total_cn_db: float | None = None
    satellite_link_result: SatelliteLinkResult | None = None


SATELLITE_TO_BEST_STATION = "satellite_to_best_station"
STATION_TO_BEST_SATELLITE = "station_to_best_satellite"
STATION_TO_STATION_BEST_SATELLITE = "station_to_station_best_satellite"


def _elevation_from_positions(satellite_position, station_position):
    return _look_angles_from_positions(
        satellite_position,
        station_position,
    )[0]


def _look_angles_from_positions(satellite_position, station_position):
    station_to_satellite = satellite_position - station_position
    station_to_satellite_unit = station_to_satellite / np.linalg.norm(
        station_to_satellite
    )
    up_unit = station_position / np.linalg.norm(station_position)
    east_unit = np.array([-up_unit[1], up_unit[0], 0.0])
    east_norm = np.linalg.norm(east_unit)

    if east_norm == 0.0:
        east_unit = np.array([0.0, 1.0, 0.0])
    else:
        east_unit = east_unit / east_norm

    north_unit = np.cross(up_unit, east_unit)
    elevation_rad = np.arcsin(
        np.clip(
            np.dot(station_to_satellite_unit, up_unit),
            -1.0,
            1.0,
        )
    )
    azimuth_rad = np.arctan2(
        np.dot(station_to_satellite_unit, east_unit),
        np.dot(station_to_satellite_unit, north_unit),
    ) % (2 * np.pi)

    return float(elevation_rad), float(azimuth_rad)


def _subsatellite_display_coordinates(satellite_position):
    satellite_norm = np.linalg.norm(satellite_position)
    if satellite_norm <= 0:
        raise ValueError("satellite position norm must be positive")

    latitude_rad = np.arcsin(
        np.clip(satellite_position[2] / satellite_norm, -1.0, 1.0)
    )
    longitude_rad = np.arctan2(satellite_position[1], satellite_position[0])

    return float(latitude_rad), float(longitude_rad)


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


def _station_names(scenario: SimulationScenario):
    return {
        station.name
        for station in scenario.ground_network.stations
    }


def _validate_station_name(scenario: SimulationScenario, station_name: str):
    if station_name not in _station_names(scenario):
        raise ValueError(f"unknown station: {station_name}")


def _calculate_one_way_budget(
    link_budget_config: LinkBudgetConfig,
    distance_m: float,
):
    return calculate_link_budget(
        eirp_dbw=link_budget_config.eirp_dbw,
        distance_m=distance_m,
        frequency_hz=link_budget_config.frequency_hz,
        bandwidth_hz=link_budget_config.bandwidth_hz,
        receiver=link_budget_config.receiver,
        atmospheric_loss_db=link_budget_config.path_losses.atmospheric_loss_db,
        polarization_loss_db=link_budget_config.path_losses.polarization_loss_db,
        pointing_loss_db=link_budget_config.path_losses.pointing_loss_db,
        miscellaneous_loss_db=link_budget_config.path_losses.miscellaneous_loss_db,
    )


def _empty_sample(
    *,
    time,
    selection_mode,
    tracked_satellite_name,
    satellite_positions,
    station_positions,
    tracked_station_name=None,
    source_station_name=None,
    destination_station_name=None,
):
    return LinkSample(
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
        selection_mode=selection_mode,
        selected_satellite_name=None,
        tracked_station_name=tracked_station_name,
        source_station_name=source_station_name,
        destination_station_name=destination_station_name,
        total_cn_db=None,
        satellite_link_result=None,
    )


def _select_satellite_to_best_station(
    *,
    time,
    tracked_satellite_name,
    satellite_positions,
    station_positions,
    minimum_elevation,
    link_budget_config,
):
    tracked_position = satellite_positions[tracked_satellite_name]
    subsatellite_latitude_rad, subsatellite_longitude_rad = (
        _subsatellite_display_coordinates(tracked_position)
    )
    candidates = []

    for station_name, station_position in station_positions.items():
        distance_m = np.linalg.norm(tracked_position - station_position)
        elevation_rad, azimuth_rad = _look_angles_from_positions(
            tracked_position,
            station_position,
        )

        if elevation_rad < minimum_elevation:
            continue

        link_budget_result = None
        cn_db = None

        if link_budget_config is not None:
            link_budget_result = _calculate_one_way_budget(
                link_budget_config,
                distance_m,
            )
            cn_db = link_budget_result.cn_db

        candidates.append({
            "station_name": station_name,
            "distance_m": float(distance_m),
            "elevation_rad": elevation_rad,
            "azimuth_rad": azimuth_rad,
            "link_budget_result": link_budget_result,
            "cn_db": cn_db,
        })

    if not candidates:
        return _empty_sample(
            time=time,
            selection_mode=SATELLITE_TO_BEST_STATION,
            tracked_satellite_name=tracked_satellite_name,
            satellite_positions=satellite_positions,
            station_positions=station_positions,
        )

    selected = (
        max(candidates, key=lambda candidate: candidate["cn_db"])
        if link_budget_config is not None
        else min(candidates, key=lambda candidate: candidate["distance_m"])
    )

    return LinkSample(
        time=float(time),
        tracked_satellite_name=tracked_satellite_name,
        satellite_positions_eci=satellite_positions,
        station_positions_eci=station_positions,
        selected_station_name=selected["station_name"],
        distance_m=selected["distance_m"],
        elevation_rad=selected["elevation_rad"],
        visible=True,
        cn_db=selected["cn_db"],
        link_budget_result=selected["link_budget_result"],
        selection_mode=SATELLITE_TO_BEST_STATION,
        selected_satellite_name=tracked_satellite_name,
        azimuth_rad=selected["azimuth_rad"],
        subsatellite_latitude_rad=subsatellite_latitude_rad,
        subsatellite_longitude_rad=subsatellite_longitude_rad,
    )


def _select_station_to_best_satellite(
    *,
    time,
    tracked_station_name,
    satellite_positions,
    station_positions,
    minimum_elevation,
    link_budget_config,
):
    station_position = station_positions[tracked_station_name]
    candidates = []

    for satellite_name, satellite_position in satellite_positions.items():
        distance_m = np.linalg.norm(satellite_position - station_position)
        elevation_rad, azimuth_rad = _look_angles_from_positions(
            satellite_position,
            station_position,
        )

        if elevation_rad < minimum_elevation:
            continue

        link_budget_result = None
        cn_db = None

        if link_budget_config is not None:
            link_budget_result = _calculate_one_way_budget(
                link_budget_config,
                distance_m,
            )
            cn_db = link_budget_result.cn_db

        candidates.append({
            "satellite_name": satellite_name,
            "distance_m": float(distance_m),
            "elevation_rad": elevation_rad,
            "azimuth_rad": azimuth_rad,
            "link_budget_result": link_budget_result,
            "cn_db": cn_db,
        })

    if not candidates:
        return _empty_sample(
            time=time,
            selection_mode=STATION_TO_BEST_SATELLITE,
            tracked_satellite_name="",
            satellite_positions=satellite_positions,
            station_positions=station_positions,
            tracked_station_name=tracked_station_name,
        )

    selected = (
        max(candidates, key=lambda candidate: candidate["cn_db"])
        if link_budget_config is not None
        else min(candidates, key=lambda candidate: candidate["distance_m"])
    )
    subsatellite_latitude_rad, subsatellite_longitude_rad = (
        _subsatellite_display_coordinates(
            satellite_positions[selected["satellite_name"]]
        )
    )

    return LinkSample(
        time=float(time),
        tracked_satellite_name=selected["satellite_name"],
        satellite_positions_eci=satellite_positions,
        station_positions_eci=station_positions,
        selected_station_name=tracked_station_name,
        distance_m=selected["distance_m"],
        elevation_rad=selected["elevation_rad"],
        visible=True,
        cn_db=selected["cn_db"],
        link_budget_result=selected["link_budget_result"],
        selection_mode=STATION_TO_BEST_SATELLITE,
        selected_satellite_name=selected["satellite_name"],
        tracked_station_name=tracked_station_name,
        azimuth_rad=selected["azimuth_rad"],
        subsatellite_latitude_rad=subsatellite_latitude_rad,
        subsatellite_longitude_rad=subsatellite_longitude_rad,
    )


def _select_station_to_station_best_satellite(
    *,
    time,
    source_station_name,
    destination_station_name,
    satellite_positions,
    station_positions,
    minimum_elevation,
    satellite_link_budget_config,
):
    source_position = station_positions[source_station_name]
    destination_position = station_positions[destination_station_name]
    candidates = []

    for satellite_name, satellite_position in satellite_positions.items():
        source_distance_m = np.linalg.norm(satellite_position - source_position)
        destination_distance_m = np.linalg.norm(
            satellite_position
            - destination_position
        )
        source_elevation_rad, source_azimuth_rad = _look_angles_from_positions(
            satellite_position,
            source_position,
        )
        destination_elevation_rad, destination_azimuth_rad = (
            _look_angles_from_positions(
                satellite_position,
                destination_position,
            )
        )

        if (
            source_elevation_rad < minimum_elevation
            or destination_elevation_rad < minimum_elevation
        ):
            continue

        satellite_link_result = None
        total_cn_db = None

        if satellite_link_budget_config is not None:
            satellite_link_result = calculate_satellite_link(
                uplink_eirp_dbw=satellite_link_budget_config.uplink_eirp_dbw,
                downlink_eirp_dbw=satellite_link_budget_config.downlink_eirp_dbw,
                uplink_distance_m=source_distance_m,
                downlink_distance_m=destination_distance_m,
                uplink_frequency_hz=(
                    satellite_link_budget_config.uplink_frequency_hz
                ),
                downlink_frequency_hz=(
                    satellite_link_budget_config.downlink_frequency_hz
                ),
                bandwidth_hz=satellite_link_budget_config.bandwidth_hz,
                satellite_receiver=(
                    satellite_link_budget_config.satellite_receiver
                ),
                ground_receiver=satellite_link_budget_config.ground_receiver,
                required_total_cn_db=(
                    satellite_link_budget_config.required_total_cn_db
                ),
                uplink_losses=satellite_link_budget_config.uplink_losses,
                downlink_losses=satellite_link_budget_config.downlink_losses,
                uplink_interference_cn_db=(
                    satellite_link_budget_config.uplink_interference_cn_db
                ),
                downlink_interference_cn_db=(
                    satellite_link_budget_config.downlink_interference_cn_db
                ),
                intermodulation_cn_db=(
                    satellite_link_budget_config.intermodulation_cn_db
                ),
            )
            total_cn_db = satellite_link_result.total_cn_db

        candidates.append({
            "satellite_name": satellite_name,
            "source_distance_m": float(source_distance_m),
            "destination_distance_m": float(destination_distance_m),
            "source_elevation_rad": source_elevation_rad,
            "destination_elevation_rad": destination_elevation_rad,
            "source_azimuth_rad": source_azimuth_rad,
            "destination_azimuth_rad": destination_azimuth_rad,
            "satellite_link_result": satellite_link_result,
            "total_cn_db": total_cn_db,
            "distance_sum_m": float(source_distance_m + destination_distance_m),
        })

    if not candidates:
        return _empty_sample(
            time=time,
            selection_mode=STATION_TO_STATION_BEST_SATELLITE,
            tracked_satellite_name="",
            satellite_positions=satellite_positions,
            station_positions=station_positions,
            source_station_name=source_station_name,
            destination_station_name=destination_station_name,
        )

    selected = (
        max(candidates, key=lambda candidate: candidate["total_cn_db"])
        if satellite_link_budget_config is not None
        else min(candidates, key=lambda candidate: candidate["distance_sum_m"])
    )
    subsatellite_latitude_rad, subsatellite_longitude_rad = (
        _subsatellite_display_coordinates(
            satellite_positions[selected["satellite_name"]]
        )
    )

    return LinkSample(
        time=float(time),
        tracked_satellite_name=selected["satellite_name"],
        satellite_positions_eci=satellite_positions,
        station_positions_eci=station_positions,
        selected_station_name=destination_station_name,
        distance_m=selected["source_distance_m"],
        elevation_rad=selected["source_elevation_rad"],
        visible=True,
        cn_db=selected["total_cn_db"],
        link_budget_result=(
            selected["satellite_link_result"].downlink
            if selected["satellite_link_result"] is not None
            else None
        ),
        selection_mode=STATION_TO_STATION_BEST_SATELLITE,
        selected_satellite_name=selected["satellite_name"],
        source_station_name=source_station_name,
        destination_station_name=destination_station_name,
        destination_distance_m=selected["destination_distance_m"],
        destination_elevation_rad=selected["destination_elevation_rad"],
        azimuth_rad=selected["source_azimuth_rad"],
        destination_azimuth_rad=selected["destination_azimuth_rad"],
        subsatellite_latitude_rad=subsatellite_latitude_rad,
        subsatellite_longitude_rad=subsatellite_longitude_rad,
        total_cn_db=selected["total_cn_db"],
        satellite_link_result=selected["satellite_link_result"],
    )


def simulate_link_selection(
    scenario: SimulationScenario,
    times,
    minimum_elevation: float,
    selection_mode: str = SATELLITE_TO_BEST_STATION,
    tracked_satellite_name: str | None = None,
    tracked_station_name: str | None = None,
    source_station_name: str | None = None,
    destination_station_name: str | None = None,
    link_budget_config: LinkBudgetConfig | None = None,
    satellite_link_budget_config: SatelliteLinkBudgetConfig | None = None,
    initial_greenwich_sidereal_angle: float = 0.0,
    earth_rotation_rate: float = EARTH_ROTATION_RATE,
) -> list[LinkSample]:
    times = np.asarray(times, dtype=float)
    if len(times) == 0:
        raise ValueError("times must not be empty")

    if selection_mode == SATELLITE_TO_BEST_STATION:
        if tracked_satellite_name is None:
            raise ValueError("tracked_satellite_name is required")
        scenario.constellation.get(tracked_satellite_name)
    elif selection_mode == STATION_TO_BEST_SATELLITE:
        if tracked_station_name is None:
            raise ValueError("tracked_station_name is required")
        _validate_station_name(scenario, tracked_station_name)
    elif selection_mode == STATION_TO_STATION_BEST_SATELLITE:
        if source_station_name is None:
            raise ValueError("source_station_name is required")
        if destination_station_name is None:
            raise ValueError("destination_station_name is required")
        _validate_station_name(scenario, source_station_name)
        _validate_station_name(scenario, destination_station_name)
    else:
        raise ValueError(f"unknown selection mode: {selection_mode}")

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
        if selection_mode == SATELLITE_TO_BEST_STATION:
            samples.append(
                _select_satellite_to_best_station(
                    time=time,
                    tracked_satellite_name=tracked_satellite_name,
                    satellite_positions=satellite_positions,
                    station_positions=station_positions,
                    minimum_elevation=minimum_elevation,
                    link_budget_config=link_budget_config,
                )
            )
            continue

        if selection_mode == STATION_TO_BEST_SATELLITE:
            samples.append(
                _select_station_to_best_satellite(
                    time=time,
                    tracked_station_name=tracked_station_name,
                    satellite_positions=satellite_positions,
                    station_positions=station_positions,
                    minimum_elevation=minimum_elevation,
                    link_budget_config=link_budget_config,
                )
            )
            continue

        samples.append(
            _select_station_to_station_best_satellite(
                time=time,
                source_station_name=source_station_name,
                destination_station_name=destination_station_name,
                satellite_positions=satellite_positions,
                station_positions=station_positions,
                minimum_elevation=minimum_elevation,
                satellite_link_budget_config=satellite_link_budget_config,
            )
        )

    return samples


def simulate_tracked_satellite_links(
    scenario: SimulationScenario,
    times,
    tracked_satellite_name: str,
    minimum_elevation: float,
    link_budget_config: LinkBudgetConfig | None = None,
    initial_greenwich_sidereal_angle: float = 0.0,
    earth_rotation_rate: float = EARTH_ROTATION_RATE,
) -> list[LinkSample]:
    return simulate_link_selection(
        scenario=scenario,
        times=times,
        minimum_elevation=minimum_elevation,
        selection_mode=SATELLITE_TO_BEST_STATION,
        tracked_satellite_name=tracked_satellite_name,
        link_budget_config=link_budget_config,
        initial_greenwich_sidereal_angle=initial_greenwich_sidereal_angle,
        earth_rotation_rate=earth_rotation_rate,
    )
