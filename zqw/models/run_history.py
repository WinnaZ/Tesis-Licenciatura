from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from models.saveable import Saveable
from models.state import State, MixedQuantumState
from utils.majorization import majorization_persistence

Substep = State | None

# Cuando la flecha se cumple con igualdad exacta M vale cero, y ahi el signo de
# un redondeo de 1e-16 alcanzaria para darla por rota. Pasa en la QFT, donde el
# primer Hadamard y la capa final de SWAP no mueven la distribucion. Los
# artefactos caen entre 1e-16 y 1e-14 y las violaciones reales en 1e-2, asi que
# cualquier tolerancia entre 1e-13 y 1e-4 da la misma tabla.
ARROW_TOL = 1e-12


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

    def drop_substeps(self) -> None:
        """Deja solo el estado final de cada paso.

        Grover registra el estado despues del oraculo y el de despues de la
        difusion, porque las animaciones muestran los dos. Un barrido solo lee
        final_state, asi que plegarlo entero guarda la mitad de los estados al
        pedo. El algoritmo queda intacto, esto lo pide el experimento.
        """
        for step in self.steps:
            step.substeps = [step.final_state]

    def __len__(self) -> int:
        return len(self.steps)

    def __iter__(self):
        return iter(self.steps)

    @property
    def final_state(self) -> State:
        return self.steps[-1].final_state if self.steps else self.initial_state

    @property
    def states(self) -> list[State]:
        """The trajectory: initial state followed by each step's final state."""
        return [self.initial_state, *(s.final_state for s in self.steps)]

    @property
    def delta_values(self):
        raise AttributeError(f"{type(self).__name__} does not support delta_values")

    def __repr__(self) -> str:
        algo = f'{self.algorithm_name}, ' if self.algorithm_name else ''
        noise = f', {self.noise_type} δ={self.noise_delta:.3f}' if self.noise_type else ''
        return f'RunHistory({algo}n={self.n_qubits}, steps={len(self.steps)}{noise})'


def _lighten(run: RunHistory) -> RunHistory:
    """A copy of `run` with every state passed through State.lightweight(), i.e.
    density matrices dropped. Used when a run is folded into a MultiRunHistory, so
    a whole sweep never holds more than one full trajectory at a time."""
    lite = RunHistory(run.n_qubits, run.n_steps, run.algorithm_name,
                      run.noise_type, run.noise_delta)
    lite.initial_state = run.initial_state.lightweight() if run.initial_state is not None else None
    for step in run.steps:
        lite.steps.append(Step(
            step.index,
            [s.lightweight() if s is not None else None for s in step.substeps],
            list(step.labels),
        ))
    return lite


class MultiRunHistory(Saveable):
    """A batch of RunHistory objects (one per swept point), plus the derived
    quantities a sweep cares about, all computed lazily from the runs rather
    than stored alongside them.

    Every run added is lightened first (see `_lighten`), so retaining the whole
    batch costs a probability vector per step, not a 2ⁿ×2ⁿ density matrix.

    Old pickles: `__setstate__` upgrades both the ancient `.histories`
    (list[RunHistory]) format and the lean `_delta_values`/`probs_seq`/... format
    into `self.runs`, keeping the lean format's stored scalars verbatim so plots
    reproduce byte-for-byte.
    """

    def __init__(self, p_min: float | None = None, lighten: bool = True):
        self.p_min = p_min
        self.lighten = lighten
        self.runs: list[RunHistory] = []
        self.marked_indices: list[int] | None = None   # set by the robustness sweeps for pmax
        self.pmax_mode = 'final'                        # 'best' takes the best step instead
        self.rate_label = 'per-iteration'               # what δ is a rate of, for the x axis
        self._derived_cache: dict[int, dict] = {}       # id(run) -> {probs_seq, m_values}

    def add(self, run: RunHistory) -> None:
        self.runs.append(_lighten(run) if self.lighten else run)

    def __getstate__(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if k != '_derived_cache'}

    def __len__(self) -> int:
        return len(self.runs)

    def __iter__(self):
        return iter(self.runs)

    def __getitem__(self, i):
        return self.runs[i]

    # --- identity ---
    @property
    def n(self) -> int:
        return self.runs[0].n_qubits

    @property
    def n_qubits(self) -> int:
        return self.runs[0].n_qubits

    @property
    def noise_type(self) -> str:
        return self.runs[0].noise_type

    @property
    def delta_values(self) -> list[float]:
        return [r.noise_delta for r in self.runs]

    # --- per-run quantities (were stored; now derived once and memoized) ---
    def _derived(self, run: RunHistory) -> dict:
        # A run never changes after add(), so its probs/majorization sequence is
        # computed once. Without this, a whole-list property called per swept
        # point (as the robustness sweeps do for their progress line) is O(N²).
        cache = self.__dict__.setdefault('_derived_cache', {})
        d = cache.get(id(run))
        if d is None:
            ps = [s.probabilities for s in run.states]
            d = {
                'probs_seq': ps,
                'm_values': [majorization_persistence(ps[k - 1], ps[k])
                             for k in range(1, len(ps))],
            }
            cache[id(run)] = d
        return d

    def _probs_seq(self, run: RunHistory) -> list[np.ndarray]:
        return self._derived(run)['probs_seq']

    def _m_values(self, run: RunHistory) -> list[float]:
        return self._derived(run)['m_values']

    def probs_of(self, run: RunHistory) -> list[np.ndarray]:
        """Probability vector of every step of a run, from the memoized cache."""
        return self._probs_seq(run)

    def m_values_of(self, run: RunHistory) -> list[float]:
        """Majorization margin M of every transition of a run; negative is broken."""
        return self._m_values(run)

    def pmax_of(self, run: RunHistory) -> float:
        """Success probability of a run: at its last step by default, or the best
        step of the run when pmax_mode == 'best' (what the gate-level thresholds
        experiment needs, since the paper maximizes over iterations)."""
        seq = self._probs_seq(run)
        states = seq if getattr(self, 'pmax_mode', 'final') == 'best' else seq[-1:]
        idx = self.marked_indices
        return max(float(sum(p[i] for i in idx)) if idx else float(p.max()) for p in states)

    def arrow_broken_of(self, run: RunHistory) -> bool:
        return any(m < -ARROW_TOL for m in self._m_values(run))

    @property
    def pmax_values(self) -> list[float]:
        if getattr(self, '_legacy_pmax', None) is not None:
            return self._legacy_pmax
        return [self.pmax_of(r) for r in self.runs]

    @property
    def arrow_broken_values(self) -> list[bool]:
        if getattr(self, '_legacy_broken', None) is not None:
            return self._legacy_broken
        return [self.arrow_broken_of(r) for r in self.runs]

    @property
    def m_values(self) -> list[list[float]]:
        return [self._m_values(r) for r in self.runs]

    @property
    def purity(self) -> list[list[float | None]]:
        return [[s.purity for s in r.states] for r in self.runs]

    @property
    def entropy(self) -> list[list[float | None]]:
        return [[s.entropy for s in r.states] for r in self.runs]

    # --- sweep summary (unchanged semantics) ---
    @property
    def delta_maj(self) -> float | None:
        return next((d for d, broken in zip(self.delta_values, self.arrow_broken_values) if broken), None)

    @property
    def delta_adv(self) -> float | None:
        if self.p_min is None:
            return None
        return next((d for d, pmax in zip(self.delta_values, self.pmax_values) if pmax <= self.p_min), None)

    def __setstate__(self, state: dict) -> None:
        self.__dict__.update(state)
        self.__dict__.setdefault('lighten', True)
        self.__dict__.setdefault('marked_indices', None)
        self.__dict__.setdefault('rate_label', 'per-iteration')
        if hasattr(self, 'runs'):
            return
        self.runs = []
        if 'histories' in state:                       # ancient: already a list[RunHistory]
            self.runs = [_lighten(h) for h in state['histories']]
        elif '_delta_values' in state:                 # lean: rehydrate populations-only runs
            self._legacy_pmax = state.get('pmax_values')
            self._legacy_broken = state.get('arrow_broken_values')
            n = state.get('_n')
            noise_type = state.get('_noise_type', '')
            for i, delta in enumerate(state['_delta_values']):
                ps = state['probs_seq'][i]
                pur = state.get('purity', [[None] * len(ps)] * len(state['_delta_values']))[i]
                ent = state.get('entropy', [[None] * len(ps)] * len(state['_delta_values']))[i]
                run = RunHistory(n, len(ps) - 1, algorithm_name='grover',
                                 noise_type=noise_type, noise_delta=delta)
                run.initial_state = MixedQuantumState(
                    None, 'initial', _probs=np.asarray(ps[0]), _purity=pur[0], _entropy=ent[0])
                for k in range(1, len(ps)):
                    run.steps.append(Step(k, [MixedQuantumState(
                        None, f'step {k}', _probs=np.asarray(ps[k]),
                        _purity=pur[k], _entropy=ent[k])], []))
                self.runs.append(run)
        # `pmax_values` / `arrow_broken_values` survive as `_legacy_*` (read by the
        # properties for byte-identical old plots); everything else is now derived.
        for k in ('_n', '_noise_type', '_delta_values', 'probs_seq', 'm_values',
                  'purity', 'entropy', 'pmax_values', 'arrow_broken_values', 'histories'):
            self.__dict__.pop(k, None)

    def __repr__(self) -> str:
        if not self.runs:
            return 'MultiRunHistory(empty)'
        d = self.delta_values
        maj = f'{self.delta_maj:.4f}' if self.delta_maj is not None else 'None'
        adv = f'{self.delta_adv:.4f}' if self.delta_adv is not None else 'None'
        return (
            f'MultiRunHistory(n={self.n}, {self.noise_type},'
            f' δ∈[{d[0]:.3f}, {d[-1]:.3f}] ×{len(d)},'
            f' p_min={self.p_min}, δ_maj={maj}, δ_adv={adv})'
        )
