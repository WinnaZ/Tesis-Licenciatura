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
        from qiskit.quantum_info import Statevector, DensityMatrix
        has_kraus = any(
            inst.operation.name == 'kraus'
            for inst in circuit.data
        )
        if has_kraus:
            dm = DensityMatrix.from_label('0' * n_qubits).evolve(circuit)
            return cls(np.sqrt(dm.probabilities()), label=label)
        sv = Statevector.from_label('0' * n_qubits).evolve(circuit)
        # Para circuitos con amplitudes reales (Grover, Deutsch-Jozsa) conservamos
        # el signo, que es información útil para graficar la evolución de amplitudes.
        # Para circuitos con amplitudes complejas (QFT y similares) el signo no tiene
        # sentido: guardamos √prob en su lugar para que probabilities() sea correcto.
        if np.allclose(sv.data.imag, 0):
            return cls(sv.data.real.copy(), label=label)
        return cls(np.sqrt(sv.probabilities()), label=label)

    def __repr__(self) -> str:
        pmax = float(self.probabilities.max())
        return f'QuantumState({self.label!r}, n={self.n_qubits}, pmax={pmax:.4f})'

    def evolve(self, circuit, label: str = "") -> QuantumState:
        from qiskit.quantum_info import Statevector
        sv = Statevector(self.amplitudes).evolve(circuit)
        return QuantumState(sv.data.real.copy(), label=label)
    
    def normalize(self) -> QuantumState:
        norm = np.linalg.norm(self.amplitudes)
        return QuantumState(self.amplitudes / norm, label=self.label) if norm > 0 else self

    @classmethod
    def from_primitive_result(cls, result, n_qubits: int, label: str = "") -> QuantumState:
        counts = result[0].data.meas.get_counts()
        N = 2 ** n_qubits
        total = sum(counts.values())
        probs = np.zeros(N)
        for bitstring, count in counts.items():
            probs[int(bitstring, 2)] = count / total
        return cls(np.sqrt(probs), label=label)


class ClassicalState(State):
    def __init__(self, measured: int, n_qubits: int, label: str = ""):
        self._measured = measured
        self._n_qubits = n_qubits
        self.label = label

    def __repr__(self) -> str:
        return f'ClassicalState(measured={self._measured}, n={self._n_qubits})'

    @property
    def probabilities(self) -> np.ndarray:
        probs = np.zeros(2 ** self._n_qubits)
        probs[self._measured] = 1.0
        return probs

    @classmethod
    def from_result(cls, result, n_qubits: int, label: str = "") -> ClassicalState:
        counts = result[0].data.meas.get_counts()
        bitstring = next(iter(counts))
        return cls(int(bitstring, 2), n_qubits, label=label)
