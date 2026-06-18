# 🛰️ SatCom Designer

A Python-based computational tool for the analysis and dimensioning of satellite communication systems.

The objective of this project is to provide an integrated environment for studying and designing satellite links, combining orbital mechanics, satellite visibility analysis, antenna pointing calculations, and communication link budget evaluation.

The tool is designed to support both educational and engineering applications, allowing users to configure satellites, ground stations, communication parameters, and analyze the resulting system performance.

---

# Features

## 🌎 Satellite Geometry Analysis

The tool provides calculations related to the relative geometry between satellites and ground stations:

- Satellite-ground distance
- Elevation angle
- Azimuth angle
- Satellite visibility
- Ground station pointing parameters

Supported configurations:

- Geostationary satellites (GEO)
- Non-geostationary satellites (LEO/MEO) *(under development)*

---

## 🛰️ Orbital Mechanics

Support for satellite position determination using orbital parameters:

- Keplerian orbital elements:
  - Semi-major axis
  - Eccentricity
  - Inclination
  - RAAN
  - Argument of perigee
  - True anomaly

Coordinate systems:

- ECI (Earth-Centered Inertial)
- ECEF (Earth-Centered Earth-Fixed)
- ENU (East-North-Up)

The orbital module allows future integration with real satellite tracking data.

---

## 📡 Link Budget Analysis

The communication module evaluates the performance of satellite links.

Implemented parameters:

### Transmitter

- Transmit power
- Antenna gain
- Pointing losses
- Atmospheric losses

### Propagation

- Free-space path loss
- Additional propagation losses

### Receiver

- Antenna gain
- Noise temperature
- Receiver losses

Computed outputs:

- EIRP
- Received power
- Noise power
- C/N ratio
- Link margin
- G/T performance

---

## 📊 Data Visualization

The tool provides graphical analysis of the system:

- Satellite visibility windows
- Elevation over time
- Link margin variations
- Ground tracks
- Communication performance indicators

Interactive visualization is supported.

---

# Architecture

The project follows a modular architecture:

```
satcom_designer/
│
├── main.py
│
├── geometry/
│   ├── coordinates.py
│   ├── visibility.py
│   └── orbit.py
│
├── link_budget/
│   ├── transmitter.py
│   ├── receiver.py
│   ├── losses.py
│   └── budget.py
│
├── models/
│   ├── satellite.py
│   ├── ground_station.py
│   └── communication_link.py
│
├── interface/
│   └── app.py
│
├── visualization/
│   ├── plots.py
│   └── maps.py
│
├── examples/
│   └── sample_configurations/
│
└── tests/
```

The separation between the mathematical core and the user interface allows the computational engine to be reused in different applications.

---

# Technologies

## Programming Language

- Python 3.11+

## Main Libraries

| Purpose | Library |
|-|-|
| Numerical computation | NumPy |
| Scientific computation | SciPy |
| Satellite tracking | Skyfield |
| Data processing | Pandas |
| Visualization | Plotly |
| Maps | Folium / Cartopy |
| User interface | Streamlit |
| Reports | ReportLab |

---

# Installation

Clone the repository:

```bash
git clone ---

cd ---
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

# Running the Application

Start the graphical interface:

```bash
streamlit run interface/app.py
```

The application will open in your browser.

---

# Example Workflow

A typical analysis follows these steps:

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

- [x] Validation
    - [x] Unit tests with known GEO scenarios
    - [x] Washington DC ↔ GEO satellite test case
    - [x] Satellite overhead case
    - [x] Satellite below horizon case
---

## Version 0.2 — Link Budget

- [ ] Transmitter chain
    - [x] Signal power representation (dBW)
    - [x] Filter losses
    - [x] Amplifier gains
    - [x] Modulator losses
    - [x] Antenna gain
    - [x] EIRP calculation

- [ ] Propagation losses
    - [ ] Free-space path loss (FSPL)
    - [ ] Atmospheric losses
    - [ ] Polarization losses

- [ ] Receiver chain
    - [ ] Antenna gain
    - [ ] System noise temperature
    - [ ] Noise power calculation

- [ ] Link performance
    - [ ] Received power calculation
    - [ ] Carrier-to-noise ratio (C/N)
    - [ ] Link margin

- [ ] Validation
    - [ ] GEO link budget reference case
    - [ ] Comparison with expected textbook values

---

## Version 0.3 — Orbit Simulation

- [ ] Keplerian orbit propagation
- [ ] ECI/ECEF transformations
- [ ] LEO satellite support
- [ ] Satellite pass prediction

---

## Version 0.4 — User Interface

- [ ] Interactive dashboard
- [ ] Input validation
- [ ] Result visualization
- [ ] Export reports

---

# Project Notes

## Units and conventions

- Internal angle representation:
    - Radians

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
- Atmospheric attenuation
- Rain fading
- Doppler effects

These will be considered in future versions if needed.

---

# Future Improvements

Possible extensions:

- Real satellite tracking using TLE data
- Automatic weather attenuation models
- Rain fading analysis
- Multi-satellite constellation analysis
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
