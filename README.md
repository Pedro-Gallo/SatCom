# 🛰️ SatCom Designer

A Python-based computational tool for the analysis and dimensioning of satellite communication systems.

The objective of this project is to provide an integrated environment for studying and designing satellite links, combining orbital mechanics, satellite visibility analysis, antenna pointing calculations, and communication link budget evaluation.

The tool is designed to support both educational and engineering applications, allowing users to configure satellites, ground stations, communication parameters, and analyze the resulting system performance.

---

# Current Scope

The current implementation focuses on the mathematical core for GEO satellite
geometry, PQW/ECI/ECEF orbital coordinate transforms, a simple 3D globe
visualization, ideal Keplerian orbit sampling, one-way and bent-pipe
thermal-noise link budgets, simple interference/intermodulation terms,
telemetry export, and a reusable constellation simulation layer. Pass
prediction, rain attenuation, and advanced propagation models are planned in
the roadmap below.

---

# Features

## 🌎 Satellite Geometry Analysis

The implemented geometry module provides calculations related to the relative geometry between satellites and ground stations:

- Satellite-ground distance
- Elevation angle
- Azimuth angle
- Satellite visibility
- Ground station pointing parameters

Supported configurations:

- Geostationary satellites (GEO)
- Low Earth orbit satellites (LEO) with instantaneous subsatellite position
- Basic non-geostationary MEO educational scenarios

---

## 🛰️ Orbital Mechanics

The orbital coordinate module provides the first building blocks for satellite
position determination:

- Rotation matrices around the x-axis and z-axis
- PQW-to-ECI transformation
- ECI-to-PQW inverse transformation
- ECI-to-ECEF transformation using the GSA
- ECEF-to-ECI inverse transformation
- Keplerian orbit state sampling at discrete times
- PQW and ECI position/velocity vectors

Supported orbital parameters:

- Keplerian orbital elements:
  - Semi-major axis
  - Eccentricity
  - Inclination
  - RAAN
  - Argument of perigee
  - True anomaly

Coordinate systems:

- PQW (Perifocal)
- ECI (Earth-Centered Inertial)
- ECEF (Earth-Centered Earth-Fixed)
- ENU (East-North-Up)

Dedicated public ENU conversion helpers, perturbation models, and ground-track
pass prediction are not implemented yet.

---

## 🛰️ Constellation Simulation

The simulation module provides reusable scenario objects and time-varying link
selection:

- Multiple satellites and multiple ground stations
- Deterministic example constellations
- Seeded random constellations and ground networks
- Closest visible ground-station selection for a tracked satellite
- Per-sample telemetry with distance, elevation, visibility, station selection,
  and optional C/N

The current target scale is small educational scenarios with 1-30 satellites and
1-30 ground stations.

---

## 📡 Link Budget Analysis

The communication module implements a simple transmitter chain using dB/dBW
gain and loss accumulation, plus a one-way clear-sky link-budget calculator.

Implemented parameters:

### Transmitter

- Transmit power
- Antenna gain
- Optional UI EIRP calculator from TX power, antenna gain, and TX losses
- Filter losses
- Amplifier gains
- Modulator losses

### Propagation

- Free-space path loss (FSPL)
- Scalar atmospheric, polarization, pointing, and miscellaneous losses

### Receiver

- Antenna gain
- Parabolic antenna gain from diameter, efficiency, and frequency
- Receiver losses
- System noise temperature
- Noise power calculation
- G/T performance

### Link Performance

- Received power
- C/N ratio
- Link margin
- Combined uplink/downlink C/N

Planned link-budget capabilities:

- Physical atmospheric attenuation models
- ITU rain attenuation with regional rain data
- Interference power or I/N inputs in addition to the current C/N terms
- Detailed transponder behavior

---

## 📊 Data Visualization

The current visualization module can render a 3D globe view with:

- Earth as a sphere
- Ground station position
- Satellite position
- Line of sight between station and satellite
- Distance, elevation, and azimuth annotations
- Constellation link tracking
- Satellite path visualization
- Elevation over time
- Azimuth, C/N, and received-power variation over time when configured
- CSV and JSON export for simulation telemetry

Planned graphical analysis:

- Satellite visibility windows
- Link margin variations
- Ground tracks
- Additional communication performance indicators and report views

A Portuguese Tkinter input window is available for scenario and link-budget
setup. It can run a fixed class-style example, generate seeded random
constellations, or let the user define satellites and ground stations manually.
Manual scenarios support adding, editing, and removing satellites/stations
before opening the Matplotlib globe animation and telemetry plots.

---

# User Interface Language

The user interface is written primarily in Portuguese, because the project is
based on a Portuguese-language satellite communications course.
Internal code, APIs, and engineering units remain in English for consistency
with Python conventions, while user-facing labels, forms, plots, help text, and
reports should use Portuguese.

UI language approach:

- Keep computational modules language-neutral and independent from UI text
- Store user-facing strings in a dedicated translation/resource layer
- Use Portuguese as the default UI language
- Keep English as an optional later translation if the project needs a broader audience
- Prefer course terminology where possible, for example `enlace`, `orçamento de enlace`,
  `estação terrena`, `satélite`, `ganho`, `perdas`, `potência recebida`, and `margem`

---

# Architecture

The project follows a modular architecture:

```
.
├── geometry/
│   ├── coordinates.py
│   ├── orbital_coordinates.py
│   ├── satellite_geometry.py
│   └── utils.py
│
├── communications/
│   ├── signal.py
│   ├── transmitter.py
│   ├── constants.py
│   ├── propagation.py
│   ├── radio_math.py
│   ├── receiver.py
│   ├── link_budget.py
│   ├── satellite_link.py
│   └── components/
│       ├── amplifier.py
│       ├── antenna.py
│       ├── filter.py
│       └── modulator.py
│
├── data/
│   ├── coastline/
│   └── rain/
│
├── simulation/
│   ├── __init__.py
│   ├── scenario.py
│   ├── link_selection.py
│   └── export.py
│
├── models/
│   ├── orbit.py
│   ├── satellite.py
│   └── ground_station.py
│
├── ui/
│   ├── __init__.py
│   ├── strings.py
│   └── tkinter_app.py
│
├── visualization/
│   └── globe.py
│
├── examples/
│   ├── animate_constellation_link.py
│   ├── animate_elliptical_orbit.py
│   ├── animate_geo_orbit.py
│   ├── animate_ground_station_tracking.py
│   ├── animate_leo_orbit.py
│   ├── animate_station_to_station_link.py
│   ├── link_budget_brasilsat_b2.py
│   ├── link_budget_geo.py
│   ├── link_budget_ku_tdma.py
│   ├── plot_elliptical_orbit.py
│   ├── plot_geo_link.py
│   ├── plot_leo_orbit.py
│   ├── run_tkinter_ui.py
│   └── plot_leo_link.py
│
└── tests/
    ├── test_brasilsat_b2_example.py
    ├── test_coordinates.py
    ├── test_constellation_examples.py
    ├── test_example_exports.py
    ├── test_export.py
    ├── test_ku_tdma_example.py
    ├── test_link_budget.py
    ├── test_tkinter_ui.py
    ├── test_orbit.py
    ├── test_orbital_coordinates.py
    ├── test_propagation.py
    ├── test_radio_math.py
    ├── test_receiver.py
    ├── test_satellite_geometry.py
    ├── test_satellite_link.py
    ├── test_simulation_links.py
    ├── test_simulation_scenario.py
    └── test_transmitter.py
```

The separation between the mathematical core and the user interface allows the computational engine to be reused in different applications.

Versioned runtime datasets live in `data/`. Local course PDFs and large
reference documents live in `ref/`, which is intentionally ignored by Git.
The globe uses the Natural Earth coastline dataset from `data/coastline/`.
Rain-related ITU grid data for the planned attenuation model is staged under
`data/rain/`.

---

# Technologies

## Programming Language

- Python 3.11+

## Main Libraries

| Purpose | Library |
|-|-|
| Numerical computation | NumPy |
| Input UI | Tkinter |
| Visualization and animation | Matplotlib |
| Testing | pytest |

Planned future libraries may include SciPy, Skyfield, Pandas, Plotly,
Folium/Cartopy, and ReportLab.

---

# Installation

Clone the repository:

```bash
git clone <repository-url>
cd SatCom
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it:

Linux/macOS:

```bash
source venv/bin/activate
```

Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

# Running the Tests

Run the current validation suite:

```bash
pytest
```

The Portuguese Tkinter UI can be launched with `python examples/run_tkinter_ui.py`.
It supports fixed examples, seeded random scenarios, and user-defined
satellites/ground stations.

---

# Running Examples

Render the Washington DC to GEO satellite example:

```bash
python examples/plot_geo_link.py
```

In headless environments, save the figure instead of opening a window:

```bash
python examples/plot_geo_link.py --save /tmp/satcom_geo_link.png --no-show
```

Render the Brasília to LEO satellite example:

```bash
python examples/plot_leo_link.py
```

In headless environments, save the figure instead of opening a window:

```bash
python examples/plot_leo_link.py --save /tmp/satcom_leo_link.png --no-show
```

Render a sampled LEO orbit in ECI:

```bash
python examples/plot_leo_orbit.py
```

In headless environments, save the figure instead of opening a window:

```bash
python examples/plot_leo_orbit.py --save /tmp/satcom_leo_orbit.png --no-show
```

Animate the LEO satellite and station link:

```bash
python examples/animate_leo_orbit.py
```

The interactive animation keeps advancing in time until the window is closed.

In headless environments, save the animation as a GIF:

```bash
python examples/animate_leo_orbit.py --save /tmp/satcom_leo_orbit.gif --no-show
```

Use `--frames` to control the finite frame count when saving. For constellation
examples, `--duration-min` sets the simulated interval from `t = 0` to the
chosen number of minutes; if omitted, the example uses one reference orbit.

Animate the GEO satellite and station link:

```bash
python examples/animate_geo_orbit.py
```

In headless environments, save the animation as a GIF:

```bash
python examples/animate_geo_orbit.py --save /tmp/satcom_geo_orbit.gif --no-show
```

Run the Washington DC to GEO 134 W link-budget example:

```bash
python examples/link_budget_geo.py
```

Run the Ku-band TDMA class-slide link-budget example:

```bash
python examples/link_budget_ku_tdma.py
```

Run the BRASILSAT B2 class-slide link-budget example:

```bash
python examples/link_budget_brasilsat_b2.py
```

Animate a deterministic constellation and the closest visible station link:

```bash
python examples/animate_constellation_link.py
```

Animate a fixed ground station tracking the best visible satellite:

```bash
python examples/animate_ground_station_tracking.py
```

Animate a fixed ground-station hop through the best visible satellite:

```bash
python examples/animate_station_to_station_link.py
```

Optional uplink/downlink interference and intermodulation C/N terms can be
included in dB:

```bash
python examples/animate_station_to_station_link.py --uplink-interference-cn 18 --downlink-interference-cn 20 --intermodulation-cn 22
```

Export simulation telemetry as CSV or JSON:

```bash
python examples/animate_station_to_station_link.py --no-show --frames 20 --duration-min 30 --export-csv /tmp/satcom_link.csv
python examples/animate_ground_station_tracking.py --no-show --frames 20 --duration-min 30 --export-json /tmp/satcom_link.json
python examples/link_budget_brasilsat_b2.py --export-csv /tmp/brasilsat.csv
```

In headless environments, save the animation as a GIF:

```bash
python examples/animate_constellation_link.py --save /tmp/satcom_constellation.gif --no-show
```

Plot an elliptical orbit:

```bash
python examples/plot_elliptical_orbit.py
```

Animate an elliptical orbit link:

```bash
python examples/animate_elliptical_orbit.py
```

Run the Portuguese Tkinter input UI:

```bash
python examples/run_tkinter_ui.py
```

The UI can run a fixed example, generate a random scenario, or let the user add
satellites and ground stations manually before opening the Matplotlib
animation. The fixed mode includes quick examples for satellite-to-station,
station-to-satellite, and station-to-station tracking. In user-defined mode,
satellites are entered with altitude,
eccentricity, inclination, RAAN, argument of perigee, and true anomaly; ground
stations are entered with latitude and longitude. Added objects can be edited
or removed before simulation.

---

# Planned Example Workflow

A future end-to-end analysis should follow these steps:

## 1. Define the Ground Station

Example:

```
Location:
Brasília, Brazil

Latitude:
-15.8°

Longitude:
-47.9°

Altitude:
1000 m
```

---

## 2. Define the Satellite

Example:

```
Type:
GEO

Longitude:
-70°

Altitude:
35786 km
```

---

## 3. Configure the Communication Link

Example:

```
Frequency:
12 GHz

Bandwidth:
36 MHz

Transmit power:
50 W

TX antenna gain:
40 dBi

RX antenna gain:
35 dBi
```

---

## 4. Analyze Results

The system returns:

```
Satellite visibility:
YES

Elevation:
48.3°

Azimuth:
312.7°

Distance:
37800 km

Free-space loss:
205.5 dB

C/N:
14.2 dB

Link margin:
5.8 dB
```

---

# Development Roadmap

## Version 0.1 — Core Geometry ✅

- [x] Ground station model
    - [x] Latitude / longitude representation
    - [x] Coordinate validation

- [x] GEO satellite model
    - [x] GEO factory creation
    - [x] Equatorial orbit assumption
    - [x] Orbital altitude handling

- [x] Satellite-ground geometry
    - [x] Central angle calculation
    - [x] Slant range (distance) calculation
    - [x] Elevation angle calculation
    - [x] Azimuth angle calculation
    - [x] Visibility check from minimum elevation angle

- [x] Validation
    - [x] Unit tests with known GEO scenarios
    - [x] Washington DC ↔ GEO satellite test case
    - [x] Satellite overhead case
    - [x] Satellite below horizon case
    - [x] Coordinate range validation tests
---

## Version 0.2 — Link Budget ✅

- [x] Transmitter chain
    - [x] Signal power representation (dBW)
    - [x] Filter losses
    - [x] Amplifier gains
    - [x] Modulator losses
    - [x] Antenna gain
    - [x] EIRP calculation

- [x] Propagation losses
    - [x] Free-space path loss (FSPL)
    - [x] Atmospheric losses as scalar optional losses
    - [x] Polarization losses as scalar optional losses
    - [x] Pointing and miscellaneous scalar optional losses

- [x] Receiver chain
    - [x] Antenna gain
    - [x] Receiver losses
    - [x] System noise temperature
    - [x] Noise power calculation
    - [x] G/T performance

- [x] Link performance
    - [x] Received power calculation
    - [x] Carrier-to-noise ratio (C/N)
    - [x] Link margin
    - [x] Combined uplink/downlink C/N

- [x] Validation
    - [x] GEO link budget reference case
    - [x] Comparison with expected textbook values

Advanced atmospheric attenuation, rain fading, and detailed transponder
behavior remain future work. Simple C/N-based interference and intermodulation
terms are available for station-to-station links.

---

## Version 0.3 — Orbit Simulation

- [x] Keplerian orbit state sampling
- [x] PQW position and velocity calculation
- [x] ECI position and velocity calculation
- [x] PQW-to-ECI coordinate transformation
- [x] ECI-to-PQW inverse transformation
- [x] ECI-to-ECEF coordinate transformation
- [x] ECEF-to-ECI inverse transformation
- [x] LEO satellite support for instantaneous position
- [x] Elliptical orbit static example
- [x] Elliptical orbit animation example
- [ ] Satellite pass prediction

---

## Version 0.4 — Constellation Simulation ✅

- [x] Reusable constellation and ground-network models
- [x] Deterministic scenario builder
- [x] Seeded random constellation builder
- [x] Seeded random ground-network builder
- [x] Closest visible station selection for a tracked satellite
- [x] Time-varying telemetry with distance and elevation
- [x] Optional C/N telemetry from link-budget inputs
- [x] Constellation animation with elevation and C/N plots

Detailed routing, handoff policies, and TLE-based constellations remain future
work.

---

## Version 0.5 — User Interface

- [x] Portuguese-first Tkinter input UI scaffold
- [x] Dedicated user-facing text resource module
- [x] Scenario controls for fixed and random examples
- [x] User-defined satellite and ground-station scenarios
- [x] Edit/remove controls for manually added scenario objects
- [x] Basic link-budget controls
- [x] Matplotlib constellation animation launched from the UI
- [x] Elevation and C/N telemetry plots
- [x] CSV/JSON export for the last simulated samples
- [x] Basic input validation and user guidance
- [ ] More advanced in-app guidance and presets
- [ ] Report-grade PDF/HTML export

---

## Version 0.6 — Link Selection Policies ✅

- [x] Generalize link selection beyond the current tracked-satellite workflow
- [x] Track one satellite and select the visible ground station with best C/N
- [x] Track one ground station and select the visible satellite with best C/N
- [x] Track two ground stations and select the visible satellite that gives the
      best station-to-station link
- [x] Use highest C/N when link-budget inputs are available
- [x] Fall back to shortest slant range when no link budget is configured
- [x] Return telemetry with selection mode, selected satellite/station, distance,
      elevation, visibility, and C/N
- [x] Add Portuguese UI controls for selection mode and station/satellite targets

---

## Version 0.7 — Physical Antenna Inputs ✅

- [x] Reuse the existing parabolic antenna gain calculation
- [x] Let the UI calculate RX gain from antenna diameter, efficiency, and
      frequency
- [x] Keep direct gain input available for class examples and comparisons
- [x] Apply physical antenna inputs to one-way RX, satellite RX, and destination
      RX in station-to-station links
- [x] Add a compact UI assistant to calculate EIRP from TX power, TX antenna
      gain, and transmitter losses
- [ ] Promote TX physical inputs into reusable communication-domain models if a
      later version needs report-grade transmitter breakdowns

---

## Version 0.8 — ITU Rain Attenuation

- [ ] Add a dedicated rain-attenuation propagation module
- [ ] Implement the ITU model using the regional rain data that will be provided
      before implementation
- [ ] Compute rain loss from station location, frequency, elevation, polarization,
      and regional rain statistics
- [ ] Expose rain attenuation separately from miscellaneous scalar losses in link
      budget outputs

---

## Version 0.9 — Simple Interference Model ✅

- [x] Add optional station-to-station uplink interference C/N, downlink
      interference C/N, and intermodulation C/N terms
- [x] Combine uplink, downlink, interference, and intermodulation using inverse
      linear C/N summation, matching the class-slide method
- [x] Use the degraded total C/N for station-to-station best-satellite selection
- [x] Expose optional interference/intermodulation inputs in the Portuguese UI
- [ ] Add alternative inputs from interference power or I/N if needed for later
      exercises
- [ ] Report explicit degradation relative to clear-sky C/N

---

## Data Export ✅

- [x] Export simulation telemetry to CSV with stable `snake_case` headers
- [x] Export simulation telemetry to JSON with metadata, summary, and samples
- [x] Include scalar geometry, selected link, link-budget, and interference
      fields without dumping full ECI position arrays
- [x] Add Portuguese UI buttons to export the last simulated samples
- [x] Add class-slide validation exports for Ku TDMA and BRASILSAT B2 examples
- [ ] Add report-grade PDF/HTML export in a future version

See `docs/roadmap.md` for the current staged implementation plan.

---

# Project Notes

## Units and conventions

- Internal angle representation:
    - Radians
    - User-facing examples may be shown in degrees, but values passed to the
      current Python API should be converted to radians first

- Internal distance representation:
    - Meters

- Power representation:
    - Linear values internally where appropriate
    - dB/dBW for communication calculations

- Longitude convention:
    - East positive
    - West negative

---

## Geometry assumptions

- Earth model:
    - Spherical Earth approximation
    - Mean Earth radius: 6378.137 km

- GEO satellite assumptions:
    - Circular equatorial orbit
    - Zero inclination
    - Fixed longitude
    - Altitude: 35786 km above Earth's surface

- Ground station coordinates:
    - Geodetic latitude/longitude
    - No terrain effects considered

---

## Current limitations

The current model does not include:

- Earth oblateness (WGS84 ellipsoid)
- Atmospheric refraction
- Terrain obstruction
- Satellite attitude/orientation
- Antenna pointing errors
- Doppler effects

Physical rain attenuation is planned for a future version. Simple
interference/intermodulation terms are implemented as equivalent C/N inputs,
but detailed interferer geometry and spectrum modeling are not included yet.

---

# Future Improvements

Possible extensions:

- Real satellite tracking using TLE data
- Full ITU/weather attenuation datasets
- Advanced multi-satellite handoff policies
- Antenna radiation pattern visualization
- Optimization of link parameters
- Monte Carlo reliability analysis

---

# Scientific Background

The project is based on concepts from satellite communication systems, including:

- Orbital mechanics
- Coordinate transformations
- Satellite visibility
- Antenna theory
- Link budget calculations
- Noise analysis
- Digital communication performance evaluation
