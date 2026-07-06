import math

from communications.constants import BOLTZMANN_CONSTANT


class Receiver:
    def __init__(
        self,
        antenna_gain_dbi: float,
        system_noise_temperature_k: float,
        losses_db: float = 0.0,
    ):
        if system_noise_temperature_k <= 0:
            raise ValueError("system_noise_temperature_k must be positive")

        if losses_db < 0:
            raise ValueError("losses_db must be non-negative")

        self.antenna_gain_dbi = antenna_gain_dbi
        self.system_noise_temperature_k = system_noise_temperature_k
        self.losses_db = losses_db

    @property
    def effective_antenna_gain_dbi(self) -> float:
        return self.antenna_gain_dbi - self.losses_db

    @property
    def g_over_t_db_per_k(self) -> float:
        return (
            self.effective_antenna_gain_dbi
            - 10 * math.log10(self.system_noise_temperature_k)
        )

    def noise_power_dbw(self, bandwidth_hz: float) -> float:
        """
        Computes thermal noise power as k Tsys B in dBW.

        Receiver losses are represented in the effective antenna gain and G/T,
        not added again to kTB.
        """

        if bandwidth_hz <= 0:
            raise ValueError("bandwidth_hz must be positive")

        noise_power_w = (
            BOLTZMANN_CONSTANT
            * self.system_noise_temperature_k
            * bandwidth_hz
        )

        return 10 * math.log10(noise_power_w)
