import numpy as np


class Signal:

    def __init__(self, power_dbw: float):
        self.power_dbw = power_dbw

    def apply_gain(self, gain_db):
        self.power_dbw += gain_db

    def apply_loss(self, loss_db):
        self.power_dbw -= loss_db