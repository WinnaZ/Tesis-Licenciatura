from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from models.quantum_state import QuantumState
from models.measurement_result import MeasurementResult

Substep = QuantumState | MeasurementResult | None


@dataclass
class Step:
    index: int
    substeps: list[Substep]

    @property
    def final_state(self) -> QuantumState | MeasurementResult:
        return next(s for s in reversed(self.substeps) if s is not None)


@dataclass
class RunHistory:
    n_qubits: int
    initial_state: QuantumState
    steps: list[Step]

    def __len__(self) -> int:
        return len(self.steps)

    def __iter__(self):
        return iter(self.steps)

    @property
    def final_state(self) -> QuantumState | MeasurementResult:
        return self.steps[-1].final_state if self.steps else self.initial_state

    @classmethod
    def from_statevectors(
        cls,
        n_qubits: int,
        initial: np.ndarray,
        step_pairs: list[tuple[np.ndarray, np.ndarray]],
    ) -> RunHistory:
        initial_state = QuantumState(initial, label="initial")
        steps = [
            Step(i + 1, [
                QuantumState(oracle, label="after oracle"),
                QuantumState(diffusion, label="after diffusion"),
            ])
            for i, (oracle, diffusion) in enumerate(step_pairs)
        ]
        return cls(n_qubits=n_qubits, initial_state=initial_state, steps=steps)

    @classmethod
    def from_shots(
        cls,
        n_qubits: int,
        step_amplitudes: list[np.ndarray],
    ) -> RunHistory:
        N = 2 ** n_qubits
        initial_state = QuantumState(np.full(N, 1 / math.sqrt(N)), label="initial")
        steps = [
            Step(k + 1, [None, QuantumState(amplitudes, label=f"step {k + 1}")])
            for k, amplitudes in enumerate(step_amplitudes)
        ]
        return cls(n_qubits=n_qubits, initial_state=initial_state, steps=steps)

    @classmethod
    def from_measurement(
        cls,
        counts: dict[str, int],
        n_qubits: int,
        n_iterations: int,
        shots: int = 0,
    ) -> RunHistory:
        N = 2 ** n_qubits
        initial_state = QuantumState(np.full(N, 1 / math.sqrt(N)), label="initial")
        measurement = MeasurementResult(counts, n_qubits=n_qubits, shots=shots)
        return cls(
            n_qubits=n_qubits,
            initial_state=initial_state,
            steps=[Step(n_iterations, [measurement])],
        )
