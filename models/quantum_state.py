from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

import numpy as np


@runtime_checkable
class HasProbabilities(Protocol):
    @property
    def probabilities(self) -> np.ndarray: ...

    @property
    def n_qubits(self) -> int: ...

    @property
    def n_states(self) -> int: ...


@dataclass
class QuantumState:
    amplitudes: np.ndarray
    label: str = ""

    @property
    def probabilities(self) -> np.ndarray:
        return self.amplitudes ** 2

    @property
    def n_qubits(self) -> int:
        return int(math.log2(len(self.amplitudes)))

    @property
    def n_states(self) -> int:
        return len(self.amplitudes)
