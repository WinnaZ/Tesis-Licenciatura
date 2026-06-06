import numpy as np

from qiskit import QuantumCircuit

from noise.Noise import Noise
from qiskit.quantum_info import Kraus


class BitPhaseFlip(Noise):
    def __init__(self, alpha: float):
        self.alpha = alpha
        self.K0 = np.sqrt(1 - alpha) * np.eye(2, dtype=complex)
        self.K1 = np.sqrt(alpha) * np.array([[0, -1j], [1j, 0]], dtype=complex)
        self.kraus_channel = Kraus([self.K0, self.K1])

    def apply(self, circuit: QuantumCircuit, qubits) -> None:
        for qubit in qubits:
            circuit.append(self.kraus_channel, [qubit])
