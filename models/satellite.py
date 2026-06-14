from dataclasses import dataclass


@dataclass
class GroundStation:

    latitude: float      # degrees
    longitude: float     # degrees
    altitude: float = 0  # meters