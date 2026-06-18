class Modulator:

    def __init__(self, loss_db):
        self.loss_db = loss_db


    def process(self, signal):

        signal.apply_loss(
            self.loss_db
        )

        return signal