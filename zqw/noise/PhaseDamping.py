import numpy as np

from noise.Noise import Noise
from qiskit.quantum_info import Kraus
from qiskit_aer.noise import phase_damping_error


class PhaseDamping(Noise):
    def __init__(self, alpha: float):
        self.alpha = alpha
        self.K0 = np.array([[1, 0], [0, np.sqrt(1 - alpha)]], dtype=complex)
        self.K1 = np.array([[0, 0], [0, np.sqrt(alpha)]], dtype=complex)
        self.kraus_channel = Kraus([self.K0, self.K1])

    def aer_single(self):
        return phase_damping_error(self.alpha)
