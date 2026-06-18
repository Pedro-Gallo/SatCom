class Amplifier:

    def __init__(self, gain_db):
        self.gain_db = gain_db

    def process(self, signal):

        signal.apply_gain(
            self.gain_db
        )

        return signal