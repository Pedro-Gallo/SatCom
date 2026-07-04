import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st

from app.strings import PT_BR as T
from communications.receiver import Receiver
from communications.satellite_link import PathLosses
from simulation import (
    LinkBudgetConfig,
    SimulationScenario,
    build_example_scenario,
    build_random_constellation,
    build_random_ground_network,
    simulate_tracked_satellite_links,
)


def build_scenario(mode, satellite_count, station_count, seed):
    if mode == T["fixed_example"]:
        return build_example_scenario()

    return SimulationScenario(
        constellation=build_random_constellation(
            count=satellite_count,
            seed=seed,
        ),
        ground_network=build_random_ground_network(
            count=station_count,
            seed=seed + 1,
        ),
    )


def samples_to_rows(samples):
    rows = []

    for sample in samples:
        rows.append({
            "tempo_min": round(sample.time / 60, 2),
            "estacao": sample.selected_station_name or "-",
            "visivel": sample.visible,
            "distancia_km": (
                round(sample.distance_m / 1000, 2)
                if sample.distance_m is not None
                else None
            ),
            "elevacao_graus": (
                round(math.degrees(sample.elevation_rad), 2)
                if sample.elevation_rad is not None
                else None
            ),
            "cn_db": (
                round(sample.cn_db, 2)
                if sample.cn_db is not None
                else None
            ),
        })

    return rows


def most_common_station(samples):
    station_names = [
        sample.selected_station_name
        for sample in samples
        if sample.selected_station_name is not None
    ]
    if not station_names:
        return "-"

    return max(set(station_names), key=station_names.count)


def main():
    st.set_page_config(page_title=T["title"], layout="wide")
    st.title(T["title"])
    st.caption(T["subtitle"])

    with st.sidebar:
        st.header(T["scenario"])
        mode = st.radio(
            T["scenario"],
            [T["fixed_example"], T["random_example"]],
        )
        satellite_count = st.slider(T["satellite_count"], 1, 30, 6)
        station_count = st.slider(T["station_count"], 1, 30, 6)
        seed = st.number_input(T["random_seed"], value=42, step=1)
        frames = st.slider(T["frames"], 20, 300, 120)
        minimum_elevation_deg = st.slider(
            T["minimum_elevation"],
            0.0,
            30.0,
            5.0,
            0.5,
        )

        st.header(T["link_budget"])
        eirp_dbw = st.number_input(T["eirp"], value=44.0)
        frequency_ghz = st.number_input(T["frequency"], value=12.0)
        bandwidth_mhz = st.number_input(T["bandwidth"], value=36.0)
        rx_gain_dbi = st.number_input(T["rx_gain"], value=35.0)
        noise_temperature_k = st.number_input(T["noise_temperature"], value=500.0)
        losses_db = st.number_input(T["losses"], value=1.0)

    scenario = build_scenario(
        mode=mode,
        satellite_count=satellite_count,
        station_count=station_count,
        seed=int(seed),
    )
    satellite_names = [
        satellite.name
        for satellite in scenario.constellation.satellites
    ]
    tracked_satellite_name = st.selectbox(
        T["tracked_satellite"],
        satellite_names,
    )
    tracked_satellite = scenario.constellation.get(tracked_satellite_name)
    times = np.linspace(0, tracked_satellite.orbit.period, frames)
    link_budget_config = LinkBudgetConfig(
        eirp_dbw=eirp_dbw,
        frequency_hz=frequency_ghz * 1e9,
        bandwidth_hz=bandwidth_mhz * 1e6,
        receiver=Receiver(
            antenna_gain_dbi=rx_gain_dbi,
            system_noise_temperature_k=noise_temperature_k,
        ),
        path_losses=PathLosses(miscellaneous_loss_db=losses_db),
    )

    samples = simulate_tracked_satellite_links(
        scenario=scenario,
        times=times,
        tracked_satellite_name=tracked_satellite_name,
        minimum_elevation=math.radians(minimum_elevation_deg),
        link_budget_config=link_budget_config,
    )
    rows = samples_to_rows(samples)
    visible_samples = [sample for sample in samples if sample.visible]
    elevations = [
        math.degrees(sample.elevation_rad)
        for sample in visible_samples
        if sample.elevation_rad is not None
    ]
    cn_values = [
        sample.cn_db
        for sample in visible_samples
        if sample.cn_db is not None
    ]

    st.subheader(T["summary"])
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(T["visible_samples"], f"{len(visible_samples)} / {len(samples)}")
    col2.metric(T["best_station"], most_common_station(samples))
    col3.metric(
        T["max_elevation"],
        f"{max(elevations):.1f} deg" if elevations else "-",
    )
    col4.metric(
        T["max_cn"],
        f"{max(cn_values):.1f} dB" if cn_values else "-",
    )

    st.subheader(T["telemetry"])
    telemetry = {
        "tempo_min": [row["tempo_min"] for row in rows],
        "elevacao_graus": [row["elevacao_graus"] for row in rows],
        "cn_db": [row["cn_db"] for row in rows],
    }
    st.line_chart(telemetry, x="tempo_min")

    st.subheader(T["table"])
    st.dataframe(rows, use_container_width=True)


if __name__ == "__main__":
    main()
