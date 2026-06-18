import os
import sys

# Look up one directory level to find the project root
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from communications.signal import Signal


class Transmitter:

    def __init__(
        self,
        components,
        antenna
    ):
        self.components = components
        self.antenna = antenna


    def transmit(self, input_power_dbw):

        signal = Signal(
            input_power_dbw
        )

        for component in self.components:
            signal = component.process(signal)

        signal = self.antenna.transmit(signal)

        return signal