from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class MeasurementResult:
    """Classical outcome of measuring a quantum circuit. NOT a quantum state."""
    counts: dict[str, int]
    n_qubits: int
    shots: int = 0

    def __post_init__(self) -> None:
        if self.shots == 0:
            self.shots = sum(self.counts.values())

    @property
    def probabilities(self) -> np.ndarray:
        probs = np.zeros(2 ** self.n_qubits)
        for bitstring, count in self.counts.items():
            probs[int(bitstring, 2)] = count / self.shots
        return probs

    @property
    def n_states(self) -> int:
        return 2 ** self.n_qubits
