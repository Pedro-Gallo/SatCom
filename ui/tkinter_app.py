import math
import os
from dataclasses import dataclass

import numpy as np

from communications.receiver import Receiver
from communications.satellite_link import PathLosses
from geometry.utils import EARTH_RADIUS
from models.ground_station import GroundStation
from models.orbit import KeplerianOrbit
from simulation import (
    Constellation,
    GroundNetwork,
    LinkBudgetConfig,
    SimulatedGroundStation,
    SimulatedSatellite,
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
class UiSatelliteInput:
    name: str
    altitude_km: float
    eccentricity: float
    inclination_deg: float
    raan_deg: float
    argument_of_perigee_deg: float
    true_anomaly_deg: float


@dataclass(frozen=True)
class UiGroundStationInput:
    name: str
    latitude_deg: float
    longitude_deg: float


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
    custom_satellites: tuple[UiSatelliteInput, ...] = ()
    custom_ground_stations: tuple[UiGroundStationInput, ...] = ()


def _deg(value):
    return math.radians(value)


def _build_custom_scenario(config: UiConfig) -> SimulationScenario:
    if not config.custom_satellites:
        raise ValueError(T["no_custom_satellites"])

    if not config.custom_ground_stations:
        raise ValueError(T["no_custom_stations"])

    for satellite in config.custom_satellites:
        if satellite.altitude_km < 0:
            raise ValueError(f"{T['invalid_value']}: altitude_km")

    satellites = tuple(
        SimulatedSatellite(
            name=satellite.name,
            orbit=KeplerianOrbit(
                semi_major_axis=EARTH_RADIUS + satellite.altitude_km * 1000,
                eccentricity=satellite.eccentricity,
                inclination=_deg(satellite.inclination_deg),
                raan=_deg(satellite.raan_deg),
                argument_of_perigee=_deg(satellite.argument_of_perigee_deg),
                true_anomaly_at_epoch=_deg(satellite.true_anomaly_deg),
            ),
        )
        for satellite in config.custom_satellites
    )
    stations = tuple(
        SimulatedGroundStation(
            name=station.name,
            ground_station=GroundStation(
                latitude=_deg(station.latitude_deg),
                longitude=_deg(station.longitude_deg),
            ),
        )
        for station in config.custom_ground_stations
    )

    return SimulationScenario(
        constellation=Constellation(satellites=satellites),
        ground_network=GroundNetwork(stations=stations),
    )


def replace_custom_item(items, index, item):
    if not 0 <= index < len(items):
        raise IndexError("custom item index out of range")

    updated_items = list(items)
    updated_items[index] = item

    return tuple(updated_items)


def remove_custom_item(items, index):
    if not 0 <= index < len(items):
        raise IndexError("custom item index out of range")

    updated_items = list(items)
    del updated_items[index]

    return tuple(updated_items)


def scenario_object_names(scenario: SimulationScenario):
    return (
        tuple(
            satellite.name
            for satellite in scenario.constellation.satellites
        ),
        tuple(
            station.name
            for station in scenario.ground_network.stations
        ),
    )


def build_ui_scenario(config: UiConfig) -> SimulationScenario:
    if config.mode == "fixed":
        return build_example_scenario()

    if config.mode == "custom":
        return _build_custom_scenario(config)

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
        self.field_widgets = {}
        self.input_widgets = []
        self.custom_widgets = []
        self.custom_sections = []
        self.custom_summary_variable = self.tk.StringVar()
        self.custom_satellites = []
        self.custom_ground_stations = []
        self.satellite_listbox = None
        self.station_listbox = None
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
            text=T["custom_mode"],
            value="custom",
            variable=self.variables["mode"],
            command=self._sync_mode_fields,
        ).grid(row=0, column=1, sticky="w", padx=(12, 0))
        ttk.Radiobutton(
            mode_frame,
            text=T["random_mode"],
            value="random",
            variable=self.variables["mode"],
            command=self._sync_mode_fields,
        ).grid(row=0, column=2, sticky="w", padx=(12, 0))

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
            self.field_widgets[key] = (label_widget, entry)
            row += 1

        custom_frame = ttk.Frame(frame)
        custom_frame.grid(row=row, column=0, columnspan=2, sticky="nsew", pady=(8, 0))
        satellite_button = ttk.Button(
            custom_frame,
            text=T["add_satellite"],
            command=self._open_satellite_dialog,
        )
        satellite_button.grid(row=0, column=0, sticky="ew")
        station_button = ttk.Button(
            custom_frame,
            text=T["add_station"],
            command=self._open_station_dialog,
        )
        station_button.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        custom_frame.columnconfigure(0, weight=1)
        custom_frame.columnconfigure(1, weight=1)

        satellite_list_frame = self._add_custom_list_controls(
            custom_frame,
            row=1,
            column=0,
            title=T["satellite_list"],
            edit_text=T["edit_satellite"],
            remove_text=T["remove_satellite"],
            edit_command=self._edit_selected_satellite,
            remove_command=self._remove_selected_satellite,
        )
        station_list_frame = self._add_custom_list_controls(
            custom_frame,
            row=1,
            column=1,
            title=T["station_list"],
            edit_text=T["edit_station"],
            remove_text=T["remove_station"],
            edit_command=self._edit_selected_station,
            remove_command=self._remove_selected_station,
        )
        self.satellite_listbox = satellite_list_frame.listbox
        self.station_listbox = station_list_frame.listbox

        summary_label = ttk.Label(
            frame,
            textvariable=self.custom_summary_variable,
        )
        summary_label.grid(row=row + 1, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.custom_widgets.extend([
            satellite_button,
            station_button,
            *satellite_list_frame.buttons,
            *station_list_frame.buttons,
        ])
        self.custom_sections.extend([custom_frame, summary_label])
        self._update_custom_summary()

        frame.columnconfigure(1, weight=1)
        self._sync_mode_fields()

        return row + 2

    def _add_custom_list_controls(
        self,
        parent,
        row,
        column,
        title,
        edit_text,
        remove_text,
        edit_command,
        remove_command,
    ):
        ttk = __import__("tkinter.ttk", fromlist=["ttk"])

        frame = ttk.Frame(parent)
        frame.grid(row=row, column=column, sticky="nsew", pady=(8, 0))
        ttk.Label(frame, text=title).grid(row=0, column=0, columnspan=2, sticky="w")

        list_frame = ttk.Frame(frame)
        list_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(2, 4))
        listbox = self.tk.Listbox(list_frame, height=4, exportselection=False)
        scrollbar = ttk.Scrollbar(
            list_frame,
            orient="vertical",
            command=listbox.yview,
        )
        listbox.configure(yscrollcommand=scrollbar.set)
        listbox.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        edit_button = ttk.Button(frame, text=edit_text, command=edit_command)
        edit_button.grid(row=2, column=0, sticky="ew")
        remove_button = ttk.Button(frame, text=remove_text, command=remove_command)
        remove_button.grid(row=2, column=1, sticky="ew", padx=(6, 0))
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(1, weight=1)

        frame.listbox = listbox
        frame.buttons = (edit_button, remove_button)

        return frame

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
            custom_satellites=tuple(self.custom_satellites),
            custom_ground_stations=tuple(self.custom_ground_stations),
        )

    def _sync_mode_fields(self):
        mode = self.variables["mode"].get()
        state_by_key = {
            key: "disabled"
            for key in self.field_widgets
        }

        if mode == "random":
            state_by_key = {
                key: "normal"
                for key in self.field_widgets
            }
        elif mode == "custom":
            state_by_key.update({
                "tracked_satellite_name": "normal",
                "minimum_elevation_deg": "normal",
                "eirp_dbw": "normal",
                "frequency_ghz": "normal",
                "bandwidth_mhz": "normal",
                "rx_gain_dbi": "normal",
                "noise_temperature_k": "normal",
                "losses_db": "normal",
                "frame_count": "normal",
                "interval_ms": "normal",
            })

        for key, widgets in self.field_widgets.items():
            for widget in widgets:
                widget.configure(state=state_by_key[key])

        custom_state = "normal" if mode == "custom" else "disabled"
        for widget in self.custom_widgets:
            widget.configure(state=custom_state)
        for section in self.custom_sections:
            if mode in ("fixed", "custom"):
                section.grid()
            else:
                section.grid_remove()
        self._update_custom_summary()

    def _update_custom_summary(self):
        satellite_names, station_names = self._current_list_names()
        self.custom_summary_variable.set(
            T["custom_summary"].format(
                satellites=len(satellite_names),
                stations=len(station_names),
            )
        )
        self._sync_custom_listboxes()

    def _sync_custom_listboxes(self):
        if self.satellite_listbox is not None:
            selected = self._selected_index(self.satellite_listbox)
            self.satellite_listbox.delete(0, self.tk.END)
            satellite_names, _ = self._current_list_names()
            for satellite_name in satellite_names:
                self.satellite_listbox.insert(self.tk.END, satellite_name)
            self._restore_selection(self.satellite_listbox, selected, satellite_names)

        if self.station_listbox is not None:
            selected = self._selected_index(self.station_listbox)
            self.station_listbox.delete(0, self.tk.END)
            _, station_names = self._current_list_names()
            for station_name in station_names:
                self.station_listbox.insert(self.tk.END, station_name)
            self._restore_selection(self.station_listbox, selected, station_names)

    def _current_list_names(self):
        mode = self.variables["mode"].get()
        if mode == "fixed":
            return scenario_object_names(build_example_scenario())

        if mode == "custom":
            return (
                tuple(
                    satellite.name
                    for satellite in self.custom_satellites
                ),
                tuple(
                    station.name
                    for station in self.custom_ground_stations
                ),
            )

        return (), ()

    def _selected_index(self, listbox):
        selection = listbox.curselection()
        return selection[0] if selection else None

    def _restore_selection(self, listbox, selected, items):
        if selected is None or not items:
            return

        index = min(selected, len(items) - 1)
        listbox.selection_set(index)
        listbox.activate(index)

    def _ensure_unique_name(self, name, existing_items, ignored_index=None):
        if not name.strip():
            raise ValueError(T["empty_name"])

        if any(
            item.name == name.strip()
            for index, item in enumerate(existing_items)
            if index != ignored_index
        ):
            raise ValueError(f"{T['duplicate_name']}: {name.strip()}")

        return name.strip()

    def _open_satellite_dialog(self):
        initial = UiSatelliteInput(
            name=f"SAT-{len(self.custom_satellites) + 1}",
            altitude_km=900,
            eccentricity=0.001,
            inclination_deg=53,
            raan_deg=25,
            argument_of_perigee_deg=40,
            true_anomaly_deg=0,
        )
        self._open_satellite_editor(
            title=T["satellite_form"],
            submit_text=T["add"],
            initial=initial,
            on_submit=lambda values: self._add_custom_satellite(values),
        )

    def _open_satellite_editor(self, title, submit_text, initial, on_submit):
        fields = (
            ("name", T["name"], initial.name),
            ("altitude_km", T["altitude"], str(initial.altitude_km)),
            ("eccentricity", T["eccentricity"], str(initial.eccentricity)),
            ("inclination_deg", T["inclination"], str(initial.inclination_deg)),
            ("raan_deg", T["raan"], str(initial.raan_deg)),
            ("argument_of_perigee_deg", T["argument_of_perigee"], str(initial.argument_of_perigee_deg)),
            ("true_anomaly_deg", T["true_anomaly"], str(initial.true_anomaly_deg)),
        )

        self._open_custom_dialog(
            title=title,
            fields=fields,
            submit_text=submit_text,
            on_submit=on_submit,
        )

    def _open_station_dialog(self):
        initial = UiGroundStationInput(
            name=f"GS-{len(self.custom_ground_stations) + 1}",
            latitude_deg=0,
            longitude_deg=0,
        )
        self._open_station_editor(
            title=T["station_form"],
            submit_text=T["add"],
            initial=initial,
            on_submit=lambda values: self._add_custom_station(values),
        )

    def _open_station_editor(self, title, submit_text, initial, on_submit):
        fields = (
            ("name", T["name"], initial.name),
            ("latitude_deg", T["latitude"], str(initial.latitude_deg)),
            ("longitude_deg", T["longitude"], str(initial.longitude_deg)),
        )

        self._open_custom_dialog(
            title=title,
            fields=fields,
            submit_text=submit_text,
            on_submit=on_submit,
        )

    def _open_custom_dialog(self, title, fields, submit_text, on_submit):
        from tkinter import messagebox

        ttk = __import__("tkinter.ttk", fromlist=["ttk"])
        dialog = self.tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()

        frame = ttk.Frame(dialog, padding=12)
        frame.grid(row=0, column=0, sticky="nsew")
        dialog.columnconfigure(0, weight=1)
        dialog.rowconfigure(0, weight=1)

        variables = {}
        for row, (key, label, initial) in enumerate(fields):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w")
            variable = self.tk.StringVar(value=initial)
            variables[key] = variable
            ttk.Entry(frame, textvariable=variable, width=18).grid(
                row=row,
                column=1,
                sticky="ew",
                pady=2,
            )

        def submit():
            try:
                on_submit({
                    key: variable.get()
                    for key, variable in variables.items()
                })
            except ValueError as exc:
                messagebox.showerror(
                    T["input_error"],
                    f"{exc}\n{T['fallback_hint']}",
                    parent=dialog,
                )
                return

            dialog.destroy()

        buttons = ttk.Frame(frame)
        buttons.grid(
            row=len(fields),
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(10, 0),
        )
        ttk.Button(buttons, text=submit_text, command=submit).grid(
            row=0,
            column=0,
            sticky="ew",
        )
        ttk.Button(buttons, text=T["cancel"], command=dialog.destroy).grid(
            row=0,
            column=1,
            sticky="ew",
            padx=(8, 0),
        )
        buttons.columnconfigure(0, weight=1)
        buttons.columnconfigure(1, weight=1)
        frame.columnconfigure(1, weight=1)

        dialog.wait_window()

    def _read_dialog_float(self, values, key):
        try:
            return float(values[key])
        except ValueError as exc:
            raise ValueError(f"{T['invalid_value']}: {key}") from exc

    def _parse_satellite_input(self, values, existing_items, ignored_index=None):
        name = self._ensure_unique_name(
            values["name"],
            existing_items,
            ignored_index=ignored_index,
        )

        return UiSatelliteInput(
            name=name,
            altitude_km=self._read_dialog_float(values, "altitude_km"),
            eccentricity=self._read_dialog_float(values, "eccentricity"),
            inclination_deg=self._read_dialog_float(values, "inclination_deg"),
            raan_deg=self._read_dialog_float(values, "raan_deg"),
            argument_of_perigee_deg=self._read_dialog_float(
                values,
                "argument_of_perigee_deg",
            ),
            true_anomaly_deg=self._read_dialog_float(values, "true_anomaly_deg"),
        )

    def _validate_custom_items(self, satellites, stations):
        _build_custom_scenario(
            UiConfig(
                mode="custom",
                custom_satellites=tuple(satellites),
                custom_ground_stations=tuple(stations),
            )
        )

    def _validate_satellite_for_save(self, satellites):
        self._validate_custom_items(
            satellites,
            self.custom_ground_stations
            or [UiGroundStationInput("TEMP", 0, 0)],
        )

    def _validate_station_for_save(self, stations):
        self._validate_custom_items(
            self.custom_satellites
            or [UiSatelliteInput("TEMP", 700, 0, 45, 0, 0, 0)],
            stations,
        )

    def _add_custom_satellite(self, values):
        satellite = self._parse_satellite_input(
            values,
            self.custom_satellites,
        )
        self._validate_satellite_for_save([
            *self.custom_satellites,
            satellite,
        ])
        self.custom_satellites.append(satellite)
        self._update_custom_summary()

    def _parse_station_input(self, values, existing_items, ignored_index=None):
        name = self._ensure_unique_name(
            values["name"],
            existing_items,
            ignored_index=ignored_index,
        )

        return UiGroundStationInput(
            name=name,
            latitude_deg=self._read_dialog_float(values, "latitude_deg"),
            longitude_deg=self._read_dialog_float(values, "longitude_deg"),
        )

    def _add_custom_station(self, values):
        station = self._parse_station_input(
            values,
            self.custom_ground_stations,
        )
        self._validate_station_for_save([
            *self.custom_ground_stations,
            station,
        ])
        self.custom_ground_stations.append(station)
        self._update_custom_summary()

    def _edit_selected_satellite(self):
        from tkinter import messagebox

        index = self._selected_index(self.satellite_listbox)
        if index is None:
            messagebox.showinfo(T["input_error"], T["select_item"])
            return

        initial = self.custom_satellites[index]

        def save(values):
            updated = self._parse_satellite_input(
                values,
                self.custom_satellites,
                ignored_index=index,
            )
            satellites = replace_custom_item(
                self.custom_satellites,
                index,
                updated,
            )
            self._validate_satellite_for_save(satellites)
            self.custom_satellites[index] = updated
            self._update_custom_summary()

        self._open_satellite_editor(
            title=T["edit_satellite_form"],
            submit_text=T["save"],
            initial=initial,
            on_submit=save,
        )

    def _edit_selected_station(self):
        from tkinter import messagebox

        index = self._selected_index(self.station_listbox)
        if index is None:
            messagebox.showinfo(T["input_error"], T["select_item"])
            return

        initial = self.custom_ground_stations[index]

        def save(values):
            updated = self._parse_station_input(
                values,
                self.custom_ground_stations,
                ignored_index=index,
            )
            stations = replace_custom_item(
                self.custom_ground_stations,
                index,
                updated,
            )
            self._validate_station_for_save(stations)
            self.custom_ground_stations[index] = updated
            self._update_custom_summary()

        self._open_station_editor(
            title=T["edit_station_form"],
            submit_text=T["save"],
            initial=initial,
            on_submit=save,
        )

    def _remove_selected_satellite(self):
        from tkinter import messagebox

        index = self._selected_index(self.satellite_listbox)
        if index is None:
            messagebox.showinfo(T["input_error"], T["select_item"])
            return

        self.custom_satellites = list(remove_custom_item(
            self.custom_satellites,
            index,
        ))
        self._update_custom_summary()

    def _remove_selected_station(self):
        from tkinter import messagebox

        index = self._selected_index(self.station_listbox)
        if index is None:
            messagebox.showinfo(T["input_error"], T["select_item"])
            return

        self.custom_ground_stations = list(remove_custom_item(
            self.custom_ground_stations,
            index,
        ))
        self._update_custom_summary()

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
