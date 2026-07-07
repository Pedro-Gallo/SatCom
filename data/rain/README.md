# Rain Propagation Data

This directory contains ITU rain-related grid data used by the planned rain
attenuation implementation.

The original recommendation PDFs are kept in `ref/rain/` and are not tracked by
Git. This directory stores only the data files needed by the code.

## ITU-R P.839

Directory:

`R-REC-P.839-4-201309-I!!ZIP-E/`

Main files:

- `h0.txt`: mean annual 0 deg C isotherm height above mean sea level, in km.
- `Lat.txt`: latitude grid, in degrees.
- `Lon.txt`: longitude grid, in degrees from 0 to 360.
- `Readme839.txt`: notes distributed with the ITU data package.

The rain height model uses:

`hR = h0 + 0.36 km`

where `hR` is the mean annual rain height above mean sea level.

## ITU-R P.837

Annual 0.01% rain-rate maps:

`P.837_R001_Maps/`

Main files:

- `R001.TXT`: rain rate exceeded for 0.01% of an average year, in mm/h.
- `LAT_R001.TXT`: latitude grid, in degrees.
- `LON_R001.TXT`: longitude grid, in degrees.

Monthly maps:

`P.837_MT_Maps/`

Main files:

- `MT_Month01.TXT` through `MT_Month12.TXT`: monthly rain-related maps.
- `LAT_MT.TXT`: latitude grid, in degrees.
- `LON_MT.TXT`: longitude grid, in degrees.

The first rain attenuation implementation should use `R001.TXT` for annual
availability calculations. Monthly maps can be integrated later if the UI needs
month-specific predictions.

## Planned Use

The rain model should read these grids, interpolate values by station
latitude/longitude, and feed the interpolated `R0.01` and rain height into the
ITU-R P.618 Earth-space attenuation method.
