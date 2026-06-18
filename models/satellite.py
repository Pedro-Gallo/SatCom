

class Satellite:
    GEO_ALTITUDE = 35786e3  # meters

    def __init__(self, latitude: float, longitude: float, altitude: float):
        self.latitude = latitude
        self.longitude = longitude
        self.altitude = altitude
        self.is_geo = False

    @classmethod
    def create_geo(cls, longitude: float):
        """
        Creates a geostationary satellite.

        Parameters:
            longitude (float): Orbital longitude in degrees.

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