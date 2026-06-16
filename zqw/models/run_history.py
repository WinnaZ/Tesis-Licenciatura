from __future__ import annotations

from dataclasses import dataclass, field

from models.saveable import Saveable
from models.state import State

Substep = State | None


@dataclass
class Step:
    index: int
    substeps: list[Substep]
    labels: list[str | None] = field(default_factory=list)

    @property
    def final_state(self) -> State:
        return next(s for s in reversed(self.substeps) if s is not None)


class RunHistory(Saveable):
    def __init__(self, n_qubits: int, n_steps: int):
        self.n_qubits = n_qubits
        self.n_steps = n_steps
        self.initial_state: State | None = None
        self.steps: list[Step] = []

    def register_initial(self, state: State) -> None:
        self.initial_state = state

    def register_step(self, *substeps: Substep, labels: list[str | None] | None = None) -> None:
        self.steps.append(Step(len(self.steps) + 1, list(substeps), labels or []))

    def __len__(self) -> int:
        return len(self.steps)

    def __iter__(self):
        return iter(self.steps)

    @property
    def final_state(self) -> State:
        return self.steps[-1].final_state if self.steps else self.initial_state

    @property
    def delta_values(self):
        raise NotImplementedError(f"{type(self).__name__} does not support delta_values")

    def __repr__(self) -> str:
        return f'RunHistory(n={self.n_qubits}, steps={len(self.steps)})'


class MultiRunHistory(Saveable):
    def __init__(self, n: int, noise_type: str, p_min: float, delta_values: list[float]):
        self.n = n                                   # number of qubits
        self.noise_type = noise_type                 # snake_case name of the noise channel
        self.p_min = p_min                           # Gawron criterion: minimum success probability to beat classical search
        self.delta_values = delta_values             # list of swept noise parameter values
        self.histories: list[RunHistory] = []        # one RunHistory per delta value, in order
        self.pmax_values: list[float] = []           # max success probability at each delta
        self.arrow_broken_values: list[bool] = []    # whether the majorization arrow broke at each delta
        self.delta_maj: float | None = None          # smallest delta where the majorization arrow first breaks
        self.delta_adv: float | None = None          # smallest delta where pmax drops below p_min (advantage lost)

    def register(self, history: RunHistory, pmax: float, arrow_broken: bool) -> None:
        self.histories.append(history)
        self.pmax_values.append(pmax)
        self.arrow_broken_values.append(arrow_broken)

    def __len__(self) -> int:
        return len(self.histories)

    def __iter__(self):
        return iter(self.histories)

    def __repr__(self) -> str:
        d0, d1 = self.delta_values[0], self.delta_values[-1]
        n = len(self.delta_values)
        step = (d1 - d0) / (n - 1) if n > 1 else 0.0
        maj = f'{self.delta_maj:.4f}' if self.delta_maj is not None else 'None'
        adv = f'{self.delta_adv:.4f}' if self.delta_adv is not None else 'None'
        return (
            f'MultiRunHistory(n={self.n}, {self.noise_type},'
            f' δ∈[{d0:.2f}, {d1:.2f}] Δ={step:.4f} ×{n},'
            f' p_min={self.p_min:.3f}, δ_maj={maj}, δ_adv={adv})'
        )
