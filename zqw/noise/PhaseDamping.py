import numpy as np

from qiskit import QuantumCircuit

from noise.Noise import Noise
from qiskit.quantum_info import Kraus


class PhaseDamping(Noise):
    def __init__(self, alpha: float):
        self.alpha = alpha
        self.K0 = np.array([[1, 0], [0, np.sqrt(1 - alpha)]], dtype=complex)
        self.K1 = np.array([[0, 0], [0, np.sqrt(alpha)]], dtype=complex)
        self.kraus_channel = Kraus([self.K0, self.K1])

    def apply(self, circuit: QuantumCircuit, qubits) -> None:
        for qubit in qubits:
            circuit.append(self.kraus_channel, [qubit])
