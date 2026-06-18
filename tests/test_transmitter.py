import os
import sys
import numpy as np

# Look up one directory level to find the project root
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from communications.transmitter import Transmitter
from communications.components.filter import Filter
from communications.components.amplifier import Amplifier
from communications.components.modulator import Modulator
from communications.components.antenna import Antenna


def test_transmitter_example():

    tx = Transmitter(

        components=[
            Filter(loss_db=2),
            Amplifier(gain_db=25),
            Modulator(loss_db=15),
            Amplifier(gain_db=25),
            Filter(loss_db=2),
        ],

        antenna=Antenna(
            gain_dbi=30
        )
    )


    signal = tx.transmit(
        input_power_dbw=1
    )


    assert np.isclose(
        signal.power_dbw,
        62,
        atol=0.01
    )