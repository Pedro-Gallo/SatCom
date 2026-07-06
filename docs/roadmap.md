# SatCom Designer Roadmap

This roadmap keeps the computational engine independent from visualization and
the future user interface.

## 1. Core Simulation Layer

- Model many satellites and many ground stations in a reusable `simulation/`
  package.
- Build deterministic examples and seeded random scenarios for demos.
- Keep random generation bounded to 1-30 satellites and 1-30 ground stations.

## 2. Time-Varying Links

- Sample all satellites and stations over time in ECI.
- Track one selected satellite.
- Select the closest visible ground station by slant range.
- Return structured telemetry with time, visibility, distance, elevation,
  selected station, and optional C/N.

## 3. Visualization

- Animate constellations with fixed colors for satellites, ground stations, and
  active links.
- Plot elevation over time.
- Plot C/N over time when link-budget inputs are available.
- Add examples for constellation tracking and elliptical orbits.

## 4. Portuguese UI

- Build the Tkinter input UI in Portuguese first.
- Keep user-facing strings in a dedicated resource module.
- Use Tkinter for parameter forms and Matplotlib for globe animation and
  telemetry plots.
- Support fixed examples, seeded random scenarios, and manually defined
  satellites/ground stations.
- Allow manually defined satellites and stations to be edited or removed before
  simulation.
- Keep internal APIs and units in English for Python consistency.

## 5. Link Selection Policies

- Generalized the current tracked-satellite link selection into explicit
  selection modes.
- Support satellite-to-best-station, station-to-best-satellite, and
  station-to-station-through-best-satellite workflows.
- Prefer the highest C/N when link-budget inputs are available.
- Fall back to shortest slant range when C/N is not available.
- Keep telemetry structured so visualization and UI consume results without
  recomputing link choices.

## 6. Physical Antenna Inputs

- Keep direct antenna gain inputs for compatibility with class examples.
- Add antenna diameter and efficiency inputs for parabolic antennas.
- Use the existing `parabolic_antenna_gain_dbi` helper as the first gain model.
- Apply physical antenna inputs to RX first, then evaluate TX/EIRP support.

## 7. ITU Rain Attenuation

- Implement rain attenuation in a dedicated propagation module.
- Use the ITU model together with regional rain data supplied before
  implementation.
- Include station location, frequency, elevation angle, polarization, and rain
  statistics in the model inputs when required.
- Report rain attenuation separately from generic miscellaneous losses.

## 8. Simple Interference Model

- Add C/(N+I) calculations while keeping existing C/N outputs.
- Start with equivalent interference power or I/N as the user-facing input.
- Report C/N, interference effect, C/(N+I), and degradation in dB.
- Use C/(N+I) for best-link selection when interference is configured.

## Future Work

- TLE ingestion and real satellite tracking.
- Ground-track pass prediction.
- Scenario presets for common GEO/LEO class exercises.
- Full report export in Portuguese.
- More detailed constellation handoff and traffic-routing policies.
