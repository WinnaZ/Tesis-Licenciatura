from __future__ import annotations

from dataclasses import dataclass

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
