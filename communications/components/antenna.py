class Antenna:

    def __init__(self, gain_dbi):
        self.gain_dbi = gain_dbi


    def transmit(self, signal):

        signal.apply_gain(
            self.gain_dbi
        )

        return signal