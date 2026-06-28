import math

import numpy as np

from geometry.orbital_coordinates import pqw_to_eci
from geometry.utils import EARTH_MU


class KeplerianOrbit:
    def __init__(
        self,
        semi_major_axis: float,
        eccentricity: float,
        inclination: float,
        raan: float,
        argument_of_perigee: float,
        true_anomaly_at_epoch: float = 0.0,
        epoch_time: float = 0.0,
        mu: float = EARTH_MU,
    ):
        if semi_major_axis <= 0:
            raise ValueError("semi_major_axis must be positive meters")

        if not 0 <= eccentricity < 1:
            raise ValueError("eccentricity must be in the interval [0, 1)")

        if not 0 <= inclination <= math.pi:
            raise ValueError("inclination must be in radians between 0 and pi")

        if mu <= 0:
            raise ValueError("mu must be positive")

        self.semi_major_axis = semi_major_axis
        self.eccentricity = eccentricity
        self.inclination = inclination
        self.raan = raan
        self.argument_of_perigee = argument_of_perigee
        self.true_anomaly_at_epoch = true_anomaly_at_epoch
        self.epoch_time = epoch_time
        self.mu = mu

    @property
    def semi_latus_rectum(self):
        return self.semi_major_axis * (1 - self.eccentricity ** 2)

    @property
    def mean_motion(self):
        return math.sqrt(self.mu / self.semi_major_axis ** 3)

    @property
    def period(self):
        return 2 * math.pi / self.mean_motion

    def radius_at_true_anomaly(self, true_anomaly: float):
        return self.semi_latus_rectum / (
            1 + self.eccentricity * math.cos(true_anomaly)
        )

    def eccentric_anomaly_from_true_anomaly(self, true_anomaly: float):
        if self.eccentricity == 0:
            return true_anomaly % (2 * math.pi)

        return math.atan2(
            math.sqrt(1 - self.eccentricity ** 2) * math.sin(true_anomaly),
            self.eccentricity + math.cos(true_anomaly)
        ) % (2 * math.pi)

    def mean_anomaly_from_eccentric_anomaly(self, eccentric_anomaly: float):
        return (
            eccentric_anomaly
            - self.eccentricity * math.sin(eccentric_anomaly)
        ) % (2 * math.pi)

    def solve_eccentric_anomaly(
        self,
        mean_anomaly: float,
        tolerance: float = 1e-12,
        max_iterations: int = 50,
    ):
        mean_anomaly = mean_anomaly % (2 * math.pi)

        if self.eccentricity == 0:
            return mean_anomaly

        eccentric_anomaly = (
            mean_anomaly
            if self.eccentricity < 0.8
            else math.pi
        )

        for _ in range(max_iterations):
            residual = (
                eccentric_anomaly
                - self.eccentricity * math.sin(eccentric_anomaly)
                - mean_anomaly
            )
            derivative = 1 - self.eccentricity * math.cos(eccentric_anomaly)
            step = residual / derivative
            eccentric_anomaly -= step

            if abs(step) < tolerance:
                return eccentric_anomaly % (2 * math.pi)

        raise RuntimeError("eccentric anomaly solver did not converge")

    def true_anomaly_from_eccentric_anomaly(self, eccentric_anomaly: float):
        if self.eccentricity == 0:
            return eccentric_anomaly % (2 * math.pi)

        return math.atan2(
            math.sqrt(1 - self.eccentricity ** 2) * math.sin(eccentric_anomaly),
            math.cos(eccentric_anomaly) - self.eccentricity
        ) % (2 * math.pi)

    def true_anomaly_at_time(self, time: float):
        eccentric_anomaly_at_epoch = self.eccentric_anomaly_from_true_anomaly(
            self.true_anomaly_at_epoch
        )
        mean_anomaly_at_epoch = self.mean_anomaly_from_eccentric_anomaly(
            eccentric_anomaly_at_epoch
        )
        mean_anomaly = (
            mean_anomaly_at_epoch
            + self.mean_motion * (time - self.epoch_time)
        )
        eccentric_anomaly = self.solve_eccentric_anomaly(mean_anomaly)

        return self.true_anomaly_from_eccentric_anomaly(eccentric_anomaly)

    def position_velocity_pqw(self, true_anomaly: float):
        p = self.semi_latus_rectum
        radius = self.radius_at_true_anomaly(true_anomaly)
        speed_factor = math.sqrt(self.mu / p)

        position = np.array([
            radius * math.cos(true_anomaly),
            radius * math.sin(true_anomaly),
            0.0,
        ])
        velocity = np.array([
            -speed_factor * math.sin(true_anomaly),
            speed_factor * (self.eccentricity + math.cos(true_anomaly)),
            0.0,
        ])

        return position, velocity

    def position_velocity_eci(self, true_anomaly: float):
        position_pqw, velocity_pqw = self.position_velocity_pqw(true_anomaly)

        return (
            pqw_to_eci(
                position_pqw,
                raan=self.raan,
                inclination=self.inclination,
                argument_of_perigee=self.argument_of_perigee,
            ),
            pqw_to_eci(
                velocity_pqw,
                raan=self.raan,
                inclination=self.inclination,
                argument_of_perigee=self.argument_of_perigee,
            ),
        )

    def state_at_time(self, time: float):
        true_anomaly = self.true_anomaly_at_time(time)
        position_eci, velocity_eci = self.position_velocity_eci(true_anomaly)

        return {
            "time": time,
            "true_anomaly": true_anomaly,
            "position_eci": position_eci,
            "velocity_eci": velocity_eci,
        }

    def sample(self, times):
        return [self.state_at_time(time) for time in times]
