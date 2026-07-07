import csv
import json
import subprocess
import sys


def run_example(*args):
    return subprocess.run(
        [sys.executable, *args],
        check=True,
        capture_output=True,
        text=True,
    )


def test_station_to_station_example_exports_csv(tmp_path):
    output_path = tmp_path / "link.csv"

    run_example(
        "examples/animate_station_to_station_link.py",
        "--no-show",
        "--frames",
        "3",
        "--duration-min",
        "20",
        "--export-csv",
        str(output_path),
    )

    with output_path.open(newline="", encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))

    assert len(rows) == 3
    assert rows[0]["source_station_name"] == "Brasilia"
    assert rows[0]["destination_station_name"] == "Washington DC"
    assert rows[-1]["time_s"] == "1200.0"


def test_ground_station_tracking_example_exports_json(tmp_path):
    output_path = tmp_path / "link.json"

    run_example(
        "examples/animate_ground_station_tracking.py",
        "--no-show",
        "--frames",
        "3",
        "--export-json",
        str(output_path),
    )

    payload = json.loads(output_path.read_text(encoding="utf-8"))

    assert payload["metadata"]["example"] == "animate_ground_station_tracking"
    assert payload["summary"]["sample_count"] == 3
    assert len(payload["samples"]) == 3


def test_brasilsat_example_exports_csv(tmp_path):
    output_path = tmp_path / "brasilsat.csv"

    run_example(
        "examples/link_budget_brasilsat_b2.py",
        "--export-csv",
        str(output_path),
    )

    with output_path.open(newline="", encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))

    assert len(rows) == 1
    assert rows[0]["example"] == "brasilsat_b2"
