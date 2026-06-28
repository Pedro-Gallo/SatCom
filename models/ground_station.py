import math


class GroundStation:
    def __init__(
        self,
        latitude: float,
        longitude: float,
    ):
        if not -math.pi / 2 <= latitude <= math.pi / 2:
            raise ValueError("latitude must be in radians between -pi/2 and pi/2")

        if not -math.pi <= longitude <= math.pi:
            raise ValueError("longitude must be in radians between -pi and pi")

        self.latitude = latitude
        self.longitude = longitude
