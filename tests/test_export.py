import csv
import json

import numpy as np

from examples.animate_station_to_station_link import build_station_to_station_samples
from simulation.export import (
    LINK_SAMPLE_FIELDNAMES,
    export_link_samples_csv,
    export_link_samples_json,
    link_sample_to_row,
    link_samples_to_rows,
    summarize_link_samples,
)


def test_link_sample_to_row_exports_scalar_telemetry():
    sample = build_station_to_station_samples(
        frame_count=1,
        uplink_interference_cn_db=18.0,
        downlink_interference_cn_db=20.0,
        intermodulation_cn_db=22.0,
    )[0]

    row = link_sample_to_row(sample)

    assert row["selection_mode"] == "station_to_station_best_satellite"
    assert row["source_station_name"] == "Brasilia"
    assert row["destination_station_name"] == "Washington DC"
    assert row["distance_km"] == sample.distance_m / 1000
    assert row["elevation_deg"] == np.rad2deg(sample.elevation_rad)
    assert row["destination_elevation_deg"] == np.rad2deg(
        sample.destination_elevation_rad
    )
    assert row["uplink_cn_db"] == sample.satellite_link_result.uplink.cn_db
    assert row["downlink_cn_db"] == sample.satellite_link_result.downlink.cn_db
    assert row["uplink_interference_cn_db"] == 18.0
    assert row["downlink_interference_cn_db"] == 20.0
    assert row["intermodulation_cn_db"] == 22.0


def test_link_samples_to_rows_preserves_one_row_per_sample():
    samples = build_station_to_station_samples(frame_count=4)

    rows = link_samples_to_rows(samples)

    assert len(rows) == 4
    assert all(set(row) == set(LINK_SAMPLE_FIELDNAMES) for row in rows)


def test_export_link_samples_csv_uses_stable_header_and_empty_none(tmp_path):
    samples = build_station_to_station_samples(frame_count=2)
    output_path = tmp_path / "samples.csv"

    export_link_samples_csv(samples, output_path)

    with output_path.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        rows = list(reader)

    assert reader.fieldnames == list(LINK_SAMPLE_FIELDNAMES)
    assert len(rows) == 2
    assert rows[0]["time_s"] == "0.0"
    assert rows[0]["uplink_interference_cn_db"] == ""


def test_export_link_samples_json_contains_metadata_summary_and_samples(tmp_path):
    samples = build_station_to_station_samples(frame_count=3)
    output_path = tmp_path / "samples.json"

    export_link_samples_json(
        samples,
        output_path,
        metadata={"case": "station-hop"},
    )

    payload = json.loads(output_path.read_text(encoding="utf-8"))

    assert payload["metadata"] == {"case": "station-hop"}
    assert payload["summary"]["sample_count"] == 3
    assert payload["summary"]["visible_count"] == 3
    assert len(payload["samples"]) == 3
    assert payload["samples"][0]["uplink_interference_cn_db"] is None


def test_summarize_link_samples_reports_visibility_and_extremes():
    samples = build_station_to_station_samples(frame_count=5)

    summary = summarize_link_samples(samples)

    assert summary["sample_count"] == 5
    assert summary["visible_count"] == 5
    assert summary["blocked_count"] == 0
    assert summary["min_cn_db"] <= summary["max_cn_db"]
    assert summary["most_common_station"] == "Washington DC"
