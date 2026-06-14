from dataclasses import dataclass


@dataclass
class GEOSatellite:

    longitude: float
    altitude: float = 35786e3