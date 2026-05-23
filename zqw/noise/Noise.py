from abc import ABC, abstractmethod

from qiskit import QuantumCircuit


class Noise(ABC):
    @abstractmethod
    def apply(self, circuit: QuantumCircuit, qubits) -> None: ...


class IdentityNoise(Noise):
    def apply(self, circuit: QuantumCircuit, qubits) -> None:
        pass
