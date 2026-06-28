import math


class Satellite:
    GEO_ALTITUDE = 35786e3  # meters

    def __init__(self, latitude: float, longitude: float, altitude: float):
        if not -math.pi / 2 <= latitude <= math.pi / 2:
            raise ValueError("latitude must be in radians between -pi/2 and pi/2")

        if not -math.pi <= longitude <= math.pi:
            raise ValueError("longitude must be in radians between -pi and pi")

        if altitude < 0:
            raise ValueError("altitude must be non-negative meters")

        self.latitude = latitude
        self.longitude = longitude
        self.altitude = altitude
        self.is_geo = False

    @classmethod
    def create_geo(cls, longitude: float):
        """
        Creates a geostationary satellite.

        Parameters:
            longitude (float): Orbital longitude in radians.

        Returns:
            Satellite: A GEO satellite located above the equator.
        """
        satellite = cls(
            latitude=0.0,
            longitude=longitude,
            altitude=cls.GEO_ALTITUDE
        )
        satellite.is_geo = True
        return satellite
