import numpy as np

from noise.Noise import Noise
from qiskit.quantum_info import Kraus
from qiskit_aer.noise import depolarizing_error


class Depolarization(Noise):
    # Pauli matrices
    X = np.array([[0,  1 ], [1,  0 ]], dtype=complex)
    Y = np.array([[0, -1j], [1j, 0 ]], dtype=complex)
    Z = np.array([[1,  0 ], [0, -1 ]], dtype=complex)

    def __init__(self, p: float):
        self.alpha = p
        # K0 = sqrt(1-3p/4) * [[1,  0], [0,  1]]
        # self.K0 = np.sqrt(1 - 3*p/4) * np.eye(2, dtype=complex)
        self.K0 = np.sqrt(1 -p) * np.eye(2, dtype=complex)
        # K1 = sqrt(p/4)    * [[0,  1], [1,  0]]
        # self.K1 = np.sqrt(p/4) * self.X
        self.K1 = np.sqrt(p/3) * self.X
        # K2 = sqrt(p/4)    * [[0, -i], [i,  0]]
        self.K2 = np.sqrt(p/3) * self.Y
        # K3 = sqrt(p/4)    * [[1,  0], [0, -1]]
        self.K3 = np.sqrt(p/3) * self.Z
        self.kraus_channel = Kraus([self.K0, self.K1, self.K2, self.K3])

    # Two conventions for one channel, and the experiments use both on purpose.
    # The Kraus operators above are Gawron's, (1-α)ρ + α/3 (XρX+YρY+ZρZ), and
    # iteration_noise_robustness sweeps α through them. Aer parameterises the same channel
    # as (1-λ)ρ + λI/2, and gate_noise_robustness sweeps λ through Aer's own
    # depolarizing_error. They describe the same channel at λ = 4α/3, which is
    # why the two experiments' thresholds are not directly comparable.

    def aer_single(self):
        return depolarizing_error(self.alpha, 1)

