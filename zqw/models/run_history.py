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
    def __init__(self, n_qubits: int, n_steps: int, algorithm_name: str = '', noise_type: str = '', noise_delta: float = 0.0):
        self.n_qubits = n_qubits
        self.n_steps = n_steps
        self.algorithm_name = algorithm_name
        self.noise_type = noise_type
        self.noise_delta = noise_delta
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
        raise AttributeError(f"{type(self).__name__} does not support delta_values")

    def __repr__(self) -> str:
        algo = f'{self.algorithm_name}, ' if self.algorithm_name else ''
        noise = f', {self.noise_type} δ={self.noise_delta:.3f}' if self.noise_type else ''
        return f'RunHistory({algo}n={self.n_qubits}, steps={len(self.steps)}{noise})'


class MultiRunHistory(Saveable):
    """
    Per-δ sweep summary. Deliberately does NOT retain the full RunHistory
    (and its per-step density matrices) for each δ — at delta_step=1e-4
    over a wide range that's thousands of runs, and a full trajectory is
    ~23MiB/run for n=8, so keeping all of them exhausts RAM long before the
    sweep finishes. Instead register() takes the already-derived per-step
    quantities (probabilities, majorization values, purity, entropy), whose
    total size across the whole sweep is negligible in comparison, and lets
    the source RunHistory get garbage-collected right after.

    Objects pickled before this change only have `.histories` (a
    list[RunHistory]) instead of the `_n`/`_noise_type`/`_delta_values`
    attributes below — the `hasattr(self, '_n')` checks keep those old
    saves loadable and plottable without migrating them.
    """
    def __init__(self, p_min: float):
        self.p_min = p_min
        self._n: int | None = None
        self._noise_type: str = ''
        self._delta_values: list[float] = []
        self.pmax_values: list[float] = []
        self.arrow_broken_values: list[bool] = []
        self.m_values: list[list[float]] = []
        self.purity: list[list[float]] = []
        self.entropy: list[list[float]] = []
        self.probs_seq: list[list] = []

    @property
    def n(self) -> int:
        return self._n if hasattr(self, '_n') else self.histories[0].n_qubits

    @property
    def noise_type(self) -> str:
        return self._noise_type if hasattr(self, '_n') else self.histories[0].noise_type

    @property
    def delta_values(self) -> list[float]:
        return self._delta_values if hasattr(self, '_n') else [h.noise_delta for h in self.histories]

    @property
    def delta_maj(self) -> float | None:
        return next((d for d, broken in zip(self.delta_values, self.arrow_broken_values) if broken), None)

    @property
    def delta_adv(self) -> float | None:
        return next((d for d, pmax in zip(self.delta_values, self.pmax_values) if pmax <= self.p_min), None)

    def register(
        self, n_qubits: int, noise_type: str, delta: float, pmax: float, arrow_broken: bool,
        m_values: list[float], purity: list[float], entropy: list[float], probs_seq: list,
    ) -> None:
        if self._n is None:
            self._n = n_qubits
            self._noise_type = noise_type
        self._delta_values.append(delta)
        self.pmax_values.append(pmax)
        self.arrow_broken_values.append(arrow_broken)
        self.m_values.append(m_values)
        self.purity.append(purity)
        self.entropy.append(entropy)
        self.probs_seq.append(probs_seq)

    def __len__(self) -> int:
        return len(self.pmax_values) if hasattr(self, '_n') else len(self.histories)

    def __iter__(self):
        if hasattr(self, '_n'):
            return iter(zip(self.delta_values, self.pmax_values, self.arrow_broken_values))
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
