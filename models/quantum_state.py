from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


class State(ABC):
    label: str

    @property
    @abstractmethod
    def probabilities(self) -> np.ndarray: ...

    @property
    def n_qubits(self) -> int:
        return int(math.log2(len(self.probabilities)))

    @property
    def n_states(self) -> int:
        return len(self.probabilities)


@dataclass
class QuantumState(State):
    amplitudes: np.ndarray
    label: str = ""

    @property
    def probabilities(self) -> np.ndarray:
        return self.amplitudes ** 2

    @classmethod
    def from_circuit(cls, circuit, n_qubits: int, label: str = "") -> QuantumState:
        from qiskit.quantum_info import Statevector
        sv = Statevector.from_label('0' * n_qubits).evolve(circuit)
        return cls(sv.data.real.copy(), label=label)

    def evolve(self, circuit, label: str = "") -> QuantumState:
        from qiskit.quantum_info import Statevector
        sv = Statevector(self.amplitudes).evolve(circuit)
        return QuantumState(sv.data.real.copy(), label=label)


class ClassicalState(State):
    def __init__(self, probabilities: np.ndarray, label: str = ""):
        self._probabilities = probabilities
        self.label = label

    @property
    def probabilities(self) -> np.ndarray:
        return self._probabilities

    @classmethod
    def from_result(cls, result, n_qubits: int, label: str = "") -> ClassicalState:
        counts = result[0].data.meas.get_counts()
        N = 2 ** n_qubits
        probs = np.zeros(N)
        for bitstring, count in counts.items():
            probs[int(bitstring, 2)] += count
        probs /= probs.sum()
        return cls(probs, label=label)
