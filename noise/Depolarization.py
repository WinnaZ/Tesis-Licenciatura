import numpy as np

from qiskit import QuantumCircuit

from noise.Noise import Noise


class Depolarization(Noise):
    # Pauli matrices
    X = np.array([[0,  1 ], [1,  0 ]], dtype=complex)
    Y = np.array([[0, -1j], [1j, 0 ]], dtype=complex)
    Z = np.array([[1,  0 ], [0, -1 ]], dtype=complex)

    def __init__(self, p: float):
        self.p = p
        # K0 = sqrt(1-3p/4) * [[1,  0], [0,  1]]
        self.K0 = np.sqrt(1 - 3*p/4) * np.eye(2, dtype=complex)
        # K1 = sqrt(p/4)    * [[0,  1], [1,  0]]
        self.K1 = np.sqrt(p/4) * self.X
        # K2 = sqrt(p/4)    * [[0, -i], [i,  0]]
        self.K2 = np.sqrt(p/4) * self.Y
        # K3 = sqrt(p/4)    * [[1,  0], [0, -1]]
        self.K3 = np.sqrt(p/4) * self.Z
        # Sampling probabilities = squared Kraus coefficients
        self._probs = [1 - 3*p/4, p/4, p/4, p/4]

    def apply(self, circuit: QuantumCircuit, qubits) -> None:
        for qubit in qubits:
            choice = np.random.choice(4, p=self._probs)
            if choice == 1:
                circuit.x(qubit)
            elif choice == 2:
                circuit.y(qubit)
            elif choice == 3:
                circuit.z(qubit)
            # choice == 0: K0 = identity, no gate needed
