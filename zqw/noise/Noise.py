from abc import ABC, abstractmethod

from qiskit import QuantumCircuit


class Noise(ABC):
    @abstractmethod
    def apply(self, circuit: QuantumCircuit, qubits) -> None: ...


