from qiskit import QuantumCircuit
from noise.Noise import Noise


class IdentityNoise(Noise):
    def apply(self, circuit: QuantumCircuit, qubits) -> None:
        pass
