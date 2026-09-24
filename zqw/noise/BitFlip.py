import numpy as np

from noise.Noise import Noise
from qiskit.quantum_info import Kraus
from qiskit_aer.noise import pauli_error


class BitFlip(Noise):
    def __init__(self, alpha: float):
        self.alpha = alpha
        self.K0 = np.sqrt(1 - alpha) * np.eye(2, dtype=complex)
        self.K1 = np.sqrt(alpha) * np.array([[0, 1], [1, 0]], dtype=complex)
        self.kraus_channel = Kraus([self.K0, self.K1])

    def aer_single(self):
        return pauli_error([('X', self.alpha), ('I', 1 - self.alpha)])
