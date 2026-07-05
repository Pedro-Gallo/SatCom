import math
import os
from dataclasses import dataclass

import numpy as np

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
from ui.strings import PT_BR as T

os.environ.setdefault("MPLCONFIGDIR", "/tmp/satcom-matplotlib")
os.makedirs(os.environ["MPLCONFIGDIR"], exist_ok=True)


@dataclass(frozen=True)
class UiConfig:
    mode: str = "fixed"
    satellite_count: int = 6
    station_count: int = 10
    seed: int = 42
    tracked_satellite_name: str = "SAT-1"
    minimum_elevation_deg: float = 5.0
    eirp_dbw: float = 44.0
    frequency_ghz: float = 12.0
    bandwidth_mhz: float = 36.0
    rx_gain_dbi: float = 35.0
    noise_temperature_k: float = 500.0
    losses_db: float = 1.0
    frame_count: int = 160
    interval_ms: int = 180


def build_ui_scenario(config: UiConfig) -> SimulationScenario:
    if config.mode == "fixed":
        return build_example_scenario()

    return SimulationScenario(
        constellation=build_random_constellation(
            count=config.satellite_count,
            seed=config.seed,
        ),
        ground_network=build_random_ground_network(
            count=config.station_count,
            seed=config.seed + 1,
        ),
    )


def build_ui_samples(config: UiConfig):
    scenario = build_ui_scenario(config)
    tracked_name = config.tracked_satellite_name
    satellite_names = [
        satellite.name
        for satellite in scenario.constellation.satellites
    ]

    if tracked_name not in satellite_names:
        tracked_name = satellite_names[0]

    tracked_satellite = scenario.constellation.get(tracked_name)
    times = np.linspace(
        0,
        tracked_satellite.orbit.period,
        int(config.frame_count),
    )
    link_budget_config = LinkBudgetConfig(
        eirp_dbw=config.eirp_dbw,
        frequency_hz=config.frequency_ghz * 1e9,
        bandwidth_hz=config.bandwidth_mhz * 1e6,
        receiver=Receiver(
            antenna_gain_dbi=config.rx_gain_dbi,
            system_noise_temperature_k=config.noise_temperature_k,
        ),
        path_losses=PathLosses(miscellaneous_loss_db=config.losses_db),
    )

    return scenario, simulate_tracked_satellite_links(
        scenario=scenario,
        times=times,
        tracked_satellite_name=tracked_name,
        minimum_elevation=math.radians(config.minimum_elevation_deg),
        link_budget_config=link_budget_config,
    )


def summarize_samples(samples):
    visible_samples = [sample for sample in samples if sample.visible]
    selected_stations = [
        sample.selected_station_name
        for sample in visible_samples
        if sample.selected_station_name is not None
    ]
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

    most_common_station = "-"
    if selected_stations:
        most_common_station = max(
            set(selected_stations),
            key=selected_stations.count,
        )

    return {
        "visible_count": len(visible_samples),
        "total_count": len(samples),
        "most_common_station": most_common_station,
        "max_elevation_deg": max(elevations) if elevations else None,
        "max_cn_db": max(cn_values) if cn_values else None,
    }


class TkinterSimulationApp:
    def __init__(self, root=None):
        import tkinter as tk

        self.tk = tk
        self.root = root or tk.Tk()
        self.root.title(T["title"])
        self.variables = {}
        self.input_widgets = []
        self.animations = []
        self._build_window()

    def _build_window(self):
        ttk = __import__("tkinter.ttk", fromlist=["ttk"])

        frame = ttk.Frame(self.root, padding=12)
        frame.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        title = ttk.Label(
            frame,
            text=T["subtitle"],
            font=("TkDefaultFont", 12, "bold"),
        )
        title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        self._add_mode_controls(frame, start_row=1)
        next_row = self._add_field_controls(frame, start_row=3)
        self._add_buttons(frame, start_row=next_row)

    def _add_mode_controls(self, frame, start_row):
        ttk = __import__("tkinter.ttk", fromlist=["ttk"])

        self.variables["mode"] = self.tk.StringVar(value="fixed")
        ttk.Label(frame, text=T["mode"]).grid(
            row=start_row,
            column=0,
            sticky="w",
        )
        mode_frame = ttk.Frame(frame)
        mode_frame.grid(row=start_row, column=1, sticky="w")
        ttk.Radiobutton(
            mode_frame,
            text=T["fixed_mode"],
            value="fixed",
            variable=self.variables["mode"],
            command=self._sync_mode_fields,
        ).grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(
            mode_frame,
            text=T["random_mode"],
            value="random",
            variable=self.variables["mode"],
            command=self._sync_mode_fields,
        ).grid(row=0, column=1, sticky="w", padx=(12, 0))

    def _add_field_controls(self, frame, start_row):
        ttk = __import__("tkinter.ttk", fromlist=["ttk"])

        fields = (
            ("satellite_count", T["satellites"], "6"),
            ("station_count", T["stations"], "10"),
            ("tracked_satellite_name", T["tracked"], "SAT-1"),
            ("minimum_elevation_deg", T["min_elevation"], "5"),
            ("eirp_dbw", T["eirp"], "44"),
            ("frequency_ghz", T["frequency"], "12"),
            ("bandwidth_mhz", T["bandwidth"], "36"),
            ("rx_gain_dbi", T["rx_gain"], "35"),
            ("noise_temperature_k", T["noise_temperature"], "500"),
            ("losses_db", T["losses"], "1"),
            ("frame_count", T["frames"], "160"),
            ("interval_ms", T["interval"], "180"),
        )
        row = start_row
        for key, label, initial in fields:
            label_widget = ttk.Label(frame, text=label)
            label_widget.grid(row=row, column=0, sticky="w")
            variable = self.tk.StringVar(value=initial)
            self.variables[key] = variable
            entry = ttk.Entry(frame, textvariable=variable, width=16)
            entry.grid(row=row, column=1, sticky="ew", pady=2)
            self.input_widgets.extend([label_widget, entry])
            row += 1

        frame.columnconfigure(1, weight=1)
        self._sync_mode_fields()

        return row

    def _add_buttons(self, frame, start_row):
        ttk = __import__("tkinter.ttk", fromlist=["ttk"])

        buttons = ttk.Frame(frame)
        buttons.grid(row=start_row, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        ttk.Button(
            buttons,
            text=T["simulate"],
            command=self._on_simulate,
        ).grid(row=0, column=0, sticky="ew")
        ttk.Button(
            buttons,
            text=T["close"],
            command=self.root.destroy,
        ).grid(row=0, column=1, sticky="ew", padx=(8, 0))
        buttons.columnconfigure(0, weight=1)
        buttons.columnconfigure(1, weight=1)

    def _read_config(self):
        def read_int(key):
            try:
                return int(float(self.variables[key].get()))
            except ValueError as exc:
                raise ValueError(f"{T['invalid_value']}: {key}") from exc

        def read_float(key):
            try:
                return float(self.variables[key].get())
            except ValueError as exc:
                raise ValueError(f"{T['invalid_value']}: {key}") from exc

        return UiConfig(
            mode=self.variables["mode"].get(),
            satellite_count=read_int("satellite_count"),
            station_count=read_int("station_count"),
            seed=42,
            tracked_satellite_name=self.variables["tracked_satellite_name"].get(),
            minimum_elevation_deg=read_float("minimum_elevation_deg"),
            eirp_dbw=read_float("eirp_dbw"),
            frequency_ghz=read_float("frequency_ghz"),
            bandwidth_mhz=read_float("bandwidth_mhz"),
            rx_gain_dbi=read_float("rx_gain_dbi"),
            noise_temperature_k=read_float("noise_temperature_k"),
            losses_db=read_float("losses_db"),
            frame_count=read_int("frame_count"),
            interval_ms=read_int("interval_ms"),
        )

    def _sync_mode_fields(self):
        state = (
            "normal"
            if self.variables["mode"].get() == "random"
            else "disabled"
        )
        for widget in self.input_widgets:
            widget.configure(state=state)

    def _on_simulate(self):
        from tkinter import messagebox

        try:
            config = self._read_config()
            _, samples = build_ui_samples(config)
            self._open_matplotlib_results(samples, config)
        except ValueError as exc:
            messagebox.showerror(
                T["input_error"],
                f"{exc}\n{T['fallback_hint']}",
            )
        except Exception as exc:
            messagebox.showerror(T["simulation_error"], str(exc))

    def _open_matplotlib_results(self, samples, config):
        import matplotlib.pyplot as plt

        from visualization.globe import animate_constellation_links

        fig, _, animation = animate_constellation_links(
            samples=samples,
            show=False,
            interval=config.interval_ms,
            frame_count=None,
            title=T["title"],
        )
        self.animations.append(animation)
        fig.canvas.manager.set_window_title(T["title"])
        plt.show(block=False)

    def run(self):
        self.root.mainloop()


def launch_tkinter_ui():
    app = TkinterSimulationApp()
    app.run()
    return app
