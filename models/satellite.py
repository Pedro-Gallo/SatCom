import math


class Satellite:
    GEO_ALTITUDE = 35786e3  # meters
    LEO_MIN_ALTITUDE = 160e3  # meters
    LEO_MAX_ALTITUDE = 2000e3  # meters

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
        self.orbit_type = None
        self.is_geo = False
        self.is_leo = False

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
        satellite.orbit_type = "GEO"
        satellite.is_geo = True
        return satellite

    @classmethod
    def create_leo(cls, latitude: float, longitude: float, altitude: float):
        """
        Creates a LEO satellite at an instantaneous subsatellite position.

        Parameters:
            latitude (float): Subsatellite latitude in radians.
            longitude (float): Subsatellite longitude in radians.
            altitude (float): Orbital altitude in meters.

        Returns:
            Satellite: A LEO satellite with the given instantaneous position.
        """

        if not cls.LEO_MIN_ALTITUDE <= altitude <= cls.LEO_MAX_ALTITUDE:
            raise ValueError("LEO altitude must be between 160 km and 2000 km")

        satellite = cls(
            latitude=latitude,
            longitude=longitude,
            altitude=altitude
        )
        satellite.orbit_type = "LEO"
        satellite.is_leo = True
        return satellite
