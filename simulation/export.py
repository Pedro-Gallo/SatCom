import csv
import json
from pathlib import Path

import numpy as np


LINK_SAMPLE_FIELDNAMES = (
    "time_s",
    "time_min",
    "selection_mode",
    "visible",
    "tracked_satellite_name",
    "selected_satellite_name",
    "tracked_station_name",
    "selected_station_name",
    "source_station_name",
    "destination_station_name",
    "distance_m",
    "distance_km",
    "destination_distance_m",
    "destination_distance_km",
    "elevation_deg",
    "destination_elevation_deg",
    "azimuth_deg",
    "destination_azimuth_deg",
    "subsatellite_latitude_deg",
    "subsatellite_longitude_deg",
    "cn_db",
    "total_cn_db",
    "fspl_db",
    "total_path_loss_db",
    "received_power_dbw",
    "noise_power_dbw",
    "g_over_t_db_per_k",
    "margin_db",
    "uplink_cn_db",
    "downlink_cn_db",
    "uplink_fspl_db",
    "downlink_fspl_db",
    "uplink_received_power_dbw",
    "downlink_received_power_dbw",
    "uplink_interference_cn_db",
    "downlink_interference_cn_db",
    "intermodulation_cn_db",
)


def _angle_deg(angle_rad):
    if angle_rad is None:
        return None

    return float(np.rad2deg(angle_rad))


def _distance_km(distance_m):
    if distance_m is None:
        return None

    return float(distance_m / 1000)


def _budget_value(link_budget_result, attribute):
    if link_budget_result is None:
        return None

    return getattr(link_budget_result, attribute)


def link_sample_to_row(sample):
    satellite_link = sample.satellite_link_result
    row = {
        "time_s": sample.time,
        "time_min": sample.time / 60,
        "selection_mode": sample.selection_mode,
        "visible": sample.visible,
        "tracked_satellite_name": sample.tracked_satellite_name,
        "selected_satellite_name": sample.selected_satellite_name,
        "tracked_station_name": sample.tracked_station_name,
        "selected_station_name": sample.selected_station_name,
        "source_station_name": sample.source_station_name,
        "destination_station_name": sample.destination_station_name,
        "distance_m": sample.distance_m,
        "distance_km": _distance_km(sample.distance_m),
        "destination_distance_m": sample.destination_distance_m,
        "destination_distance_km": _distance_km(sample.destination_distance_m),
        "elevation_deg": _angle_deg(sample.elevation_rad),
        "destination_elevation_deg": _angle_deg(sample.destination_elevation_rad),
        "azimuth_deg": _angle_deg(sample.azimuth_rad),
        "destination_azimuth_deg": _angle_deg(sample.destination_azimuth_rad),
        "subsatellite_latitude_deg": _angle_deg(sample.subsatellite_latitude_rad),
        "subsatellite_longitude_deg": _angle_deg(sample.subsatellite_longitude_rad),
        "cn_db": sample.cn_db,
        "total_cn_db": sample.total_cn_db,
        "fspl_db": _budget_value(sample.link_budget_result, "fspl_db"),
        "total_path_loss_db": _budget_value(
            sample.link_budget_result,
            "total_path_loss_db",
        ),
        "received_power_dbw": _budget_value(
            sample.link_budget_result,
            "received_power_dbw",
        ),
        "noise_power_dbw": _budget_value(
            sample.link_budget_result,
            "noise_power_dbw",
        ),
        "g_over_t_db_per_k": _budget_value(
            sample.link_budget_result,
            "g_over_t_db_per_k",
        ),
        "margin_db": _budget_value(sample.link_budget_result, "margin_db"),
        "uplink_cn_db": satellite_link.uplink.cn_db if satellite_link else None,
        "downlink_cn_db": satellite_link.downlink.cn_db if satellite_link else None,
        "uplink_fspl_db": satellite_link.uplink.fspl_db if satellite_link else None,
        "downlink_fspl_db": (
            satellite_link.downlink.fspl_db if satellite_link else None
        ),
        "uplink_received_power_dbw": (
            satellite_link.uplink.received_power_dbw if satellite_link else None
        ),
        "downlink_received_power_dbw": (
            satellite_link.downlink.received_power_dbw if satellite_link else None
        ),
        "uplink_interference_cn_db": (
            satellite_link.uplink_interference_cn_db if satellite_link else None
        ),
        "downlink_interference_cn_db": (
            satellite_link.downlink_interference_cn_db if satellite_link else None
        ),
        "intermodulation_cn_db": (
            satellite_link.intermodulation_cn_db if satellite_link else None
        ),
    }

    return row


def link_samples_to_rows(samples):
    return [link_sample_to_row(sample) for sample in samples]


def summarize_link_samples(samples):
    sample_count = len(samples)
    visible_samples = [sample for sample in samples if sample.visible]
    cn_values = [
        sample.cn_db
        for sample in visible_samples
        if sample.cn_db is not None
    ]
    elevation_values = [
        _angle_deg(sample.elevation_rad)
        for sample in visible_samples
        if sample.elevation_rad is not None
    ]
    selected_satellites = [
        sample.selected_satellite_name
        for sample in visible_samples
        if sample.selected_satellite_name is not None
    ]
    selected_stations = [
        sample.selected_station_name
        for sample in visible_samples
        if sample.selected_station_name is not None
    ]

    def most_common(values):
        if not values:
            return None

        return max(set(values), key=values.count)

    return {
        "sample_count": sample_count,
        "visible_count": len(visible_samples),
        "blocked_count": sample_count - len(visible_samples),
        "visibility_fraction": (
            len(visible_samples) / sample_count
            if sample_count
            else 0.0
        ),
        "min_cn_db": min(cn_values) if cn_values else None,
        "max_cn_db": max(cn_values) if cn_values else None,
        "max_elevation_deg": max(elevation_values) if elevation_values else None,
        "most_common_satellite": most_common(selected_satellites),
        "most_common_station": most_common(selected_stations),
    }


def _normalize_rows(rows, fieldnames=None):
    rows = list(rows)
    if fieldnames is None:
        fieldnames = []
        seen = set()
        for row in rows:
            for key in row:
                if key not in seen:
                    fieldnames.append(key)
                    seen.add(key)

    return rows, tuple(fieldnames)


def _csv_value(value):
    if value is None:
        return ""

    return value


def export_rows_csv(rows, path, fieldnames=None):
    rows, fieldnames = _normalize_rows(rows, fieldnames=fieldnames)
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({
                fieldname: _csv_value(row.get(fieldname))
                for fieldname in fieldnames
            })


def export_rows_json(rows, path, metadata=None, summary=None):
    path = Path(path)
    payload = {
        "metadata": metadata or {},
        "summary": summary or {},
        "rows": list(rows),
    }
    with path.open("w", encoding="utf-8") as json_file:
        json.dump(payload, json_file, indent=2)


def export_link_samples_csv(samples, path):
    export_rows_csv(
        link_samples_to_rows(samples),
        path,
        fieldnames=LINK_SAMPLE_FIELDNAMES,
    )


def export_link_samples_json(samples, path, metadata=None):
    path = Path(path)
    payload = {
        "metadata": metadata or {},
        "summary": summarize_link_samples(samples),
        "samples": link_samples_to_rows(samples),
    }
    with path.open("w", encoding="utf-8") as json_file:
        json.dump(payload, json_file, indent=2)
