from __future__ import annotations

import numpy as np

from models.run_history import MultiRunHistory, RunHistory
from models.state import MixedQuantumState


class MajorizationStats(MultiRunHistory):
    """An ensemble of random-circuit runs plus the averaged Lorenz-curve
    statistics of Vallejos, de Melo & Carlo (Phys. Rev. A 104, 012602).

    For each recorded step it holds, over all realizations:
      avg_lorenz[j]  the mean cumulant curve  <F(k)>          (paper Fig. 2)
      sd_lorenz[j]   its standard deviation   sigma[F(k)]      (paper Fig. 3)

    IS-A MultiRunHistory: `stats[3]` is a RunHistory and every per-run grapher
    (`lorenz_curves`, `majorization`, ...) works on it. Only `keep` of the
    realizations are retained as runs; the statistics are accumulated over all.
    """

    def __init__(self, algo_label: str = '', keep: int = 25):
        super().__init__(p_min=None, lighten=True)
        self.algo_label = algo_label   # full repr(algo), for __repr__ / summary
        self.label = algo_label        # short tag for plot legends (set by the experiment)
        self.keep = keep
        self._n_qubits: int | None = None
        self.realizations: int = 0
        self.recorded_gate_counts: list[int] = []
        self.k_grid: np.ndarray | None = None            # (N+1,)  = arange(N+1)/N
        self.avg_lorenz: np.ndarray | None = None        # (S, N+1)
        self.sd_lorenz: np.ndarray | None = None         # (S, N+1)
        self.avg_persistence: np.ndarray | None = None   # (S-1,)  worst partial-sum gap of the averaged curves; >=0 => decreasing majorization holds on average
        self.crossing_rate: np.ndarray | None = None     # (S-1,)  frac of realizations where the two Lorenz curves cross at that step
        self.final_avg_pmax: float = 0.0
        self.final_sd_pmax: float = 0.0

    @property
    def n_qubits(self) -> int:
        if self._n_qubits is not None:
            return self._n_qubits
        return self.runs[0].n_qubits

    @property
    def n(self) -> int:
        return self.n_qubits

    def averaged_history(self) -> RunHistory:
        """The ensemble-averaged trajectory as a plain RunHistory: each recorded
        step is a populations-only state whose probabilities are the averaged
        sorted-descending vector (so lorenz_curve of it is exactly avg_lorenz[j]).
        Lets the per-run graphers -- lorenz_curves, histogram, majorization --
        run on the average, not just on individual kept realizations."""
        rh = RunHistory(self.n_qubits, len(self.recorded_gate_counts) - 1,
                        algorithm_name='ensemble avg')
        for j, gates in enumerate(self.recorded_gate_counts):
            p = np.clip(np.diff(self.avg_lorenz[j]), 0.0, None)
            state = MixedQuantumState(None, f'{gates} gates', _probs=p / p.sum())
            rh.register_initial(state) if j == 0 else rh.register_step(state)
        return rh

    def __repr__(self) -> str:
        s = len(self.recorded_gate_counts)
        return (f'MajorizationStats({self.algo_label}, realizations={self.realizations}, '
                f'recorded={s}, kept={len(self.runs)})')
