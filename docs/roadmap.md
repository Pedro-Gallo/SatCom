# SatCom Designer Roadmap

This roadmap keeps the computational engine independent from visualization and
the future user interface.

Versioned runtime datasets live in `data/`; local course PDFs and larger
reference documents live in ignored `ref/` directories. This keeps examples
reproducible without committing classroom slide decks or large reference PDFs.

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

- Direct antenna gain inputs remain available for compatibility with class
  examples.
- The UI can calculate RX gain from parabolic antenna diameter, efficiency, and
  link frequency.
- The existing `parabolic_antenna_gain_dbi` helper is the first gain model.
- Physical RX gain inputs apply to one-way links, satellite receivers, and
  destination receivers.
- The UI keeps EIRP as the main input and offers a compact calculator dialog for
  TX power, TX antenna gain, and transmitter losses.
- Deeper TX/EIRP component modeling remains future work for report-grade
  transmitter breakdowns.

## 7. ITU Rain Attenuation

- Implement rain attenuation in a dedicated propagation module.
- Use the ITU model together with regional rain data staged under `data/rain/`.
- Include station location, frequency, elevation angle, polarization, and rain
  statistics in the model inputs when required.
- Report rain attenuation separately from generic miscellaneous losses.

## 8. Simple Interference Model

- Implemented first pass: optional uplink interference C/N, downlink
  interference C/N, and intermodulation C/N for station-to-station links.
- Combine all active terms with inverse linear C/N summation, consistent with
  the Part 4 class-slide method.
- Use the degraded total C/N for best-satellite selection when those optional
  terms are configured.
- Planned refinement: accept interference power or I/N inputs and report the
  degradation relative to clear-sky C/N explicitly.

## 9. Data Export

- Export structured simulation telemetry to CSV and JSON.
- Keep CSV headers stable in English `snake_case` for scripts and spreadsheets.
- Include JSON metadata, summary metrics, and per-sample rows.
- Export class-slide validation examples, including Ku TDMA and BRASILSAT B2.
- Keep report-grade PDF/HTML output as a later UI/reporting feature.

## Future Work

- TLE ingestion and real satellite tracking.
- Ground-track pass prediction.
- Scenario presets for common GEO/LEO class exercises.
- Full PDF/HTML report export in Portuguese.
- More detailed constellation handoff and traffic-routing policies.
