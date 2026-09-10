"""Average the Lorenz-curve statistics of Vallejos, de Melo & Carlo
(Phys. Rev. A 104, 012602) over many random realizations of an algorithm.

Algorithm-agnostic, like `shots`: it takes any constructed `Algorithm` that
implements `reseed()` (currently `RandomCircuit`), runs it `realizations` times
with independent seeds, and folds each trajectory's per-step Lorenz curves into
running mean / std accumulators.
"""
from __future__ import annotations

import numpy as np

from experiments.experiment import Experiment
from models.majorization_stats import MajorizationStats
from utils.majorization import lorenz_curve
from utils.printers import print_progress_bar


class _Welford:
    """Vectorised running mean / M2 over realizations (Welford's algorithm)."""

    def __init__(self):
        self.count = 0
        self.mean: np.ndarray | None = None
        self.M2: np.ndarray | None = None

    def update(self, x: np.ndarray) -> None:
        x = np.asarray(x, dtype=float)
        if self.mean is None:
            self.mean = np.zeros_like(x)
            self.M2 = np.zeros_like(x)
        self.count += 1
        delta = x - self.mean
        self.mean += delta / self.count
        self.M2 += delta * (x - self.mean)

    @property
    def sd(self) -> np.ndarray:
        if self.count < 2:
            return np.zeros_like(self.mean)
        return np.sqrt(self.M2 / (self.count - 1))


class MajorizationEnsemble(Experiment):
    name = 'majorization_ensemble'

    def __init__(self, algo, realizations: int = 500, seed: int = None, keep: int = 25):
        self.algo = algo
        self.realizations = int(realizations)
        self.seed = seed
        self.keep = int(keep)

    def run(self, verbosity: int = 1) -> MajorizationStats:
        result = MajorizationStats(repr(self.algo), keep=self.keep)
        result.realizations = self.realizations
        children = np.random.SeedSequence(self.seed).spawn(self.realizations)

        lor: list[_Welford] | None = None
        crossings: np.ndarray | None = None   # per recorded gap: # realizations where the two curves cross
        pmax_w = _Welford()

        for r in range(self.realizations):
            run = self.algo.reseed(children[r]).run(verbosity=0)
            probs = [s.probabilities for s in run.states]
            curves = [lorenz_curve(p) for p in probs]

            if lor is None:
                S = len(curves)
                lor = [_Welford() for _ in range(S)]
                crossings = np.zeros(S - 1)
                N = len(probs[0])
                result._n_qubits = run.n_qubits
                result.k_grid = np.arange(N + 1) / N
                re = int(getattr(self.algo, 'record_every', 1))
                result.recorded_gate_counts = [0] + [
                    min((j + 1) * re, getattr(self.algo, 'steps', (j + 1) * re))
                    for j in range(S - 1)
                ]

            for j, c in enumerate(curves):
                lor[j].update(c)
            # Vallejos et al. Fig. 1(a): within one realization a step is often a
            # *crossing* (the two Lorenz curves are not majorization-ordered
            # either way). d = curve[j] - curve[j-1]; crossing iff min(d) < 0 and
            # max(d) > 0. These vanish under averaging (Fig. 1b), leaving clean
            # decreasing majorization.
            for j in range(1, len(curves)):
                d = curves[j] - curves[j - 1]
                if d.min() < -1e-9 and d.max() > 1e-9:
                    crossings[j - 1] += 1
            pmax_w.update(np.array([float(probs[-1].max())]))

            if r < self.keep:
                result.add(run)

            if verbosity >= 1:
                print_progress_bar(r + 1, self.realizations, label='realizations')

        result.avg_lorenz = np.stack([w.mean for w in lor])
        result.sd_lorenz = np.stack([w.sd for w in lor])
        # decreasing majorization *on average*: does averaged curve j-1 sit above
        # averaged curve j at every partial sum? >= 0 (within noise) means yes.
        A = result.avg_lorenz
        result.avg_persistence = np.array(
            [float(np.min(A[j - 1] - A[j])) for j in range(1, len(A))]
        )
        result.crossing_rate = crossings / self.realizations
        result.final_avg_pmax = float(pmax_w.mean[0])
        result.final_sd_pmax = float(pmax_w.sd[0])

        if verbosity >= 1:
            print()
            self._print_summary(result)
        return result

    def _print_summary(self, result: MajorizationStats) -> None:
        print(f'  {result.algo_label}')
        print(f'  realizations={result.realizations}  recorded steps={len(result.recorded_gate_counts)}'
              f'  kept={len(result.runs)}')
        print(f'  final max p  = {result.final_avg_pmax:.4f} ± {result.final_sd_pmax:.4f}')
        print(f'  max sigma[F(k)] (asymptotic) = {float(result.sd_lorenz.max()):.4f}')
        worst = float(result.avg_persistence.min())
        print(f'  decreasing majorization on average: worst partial-sum gap = {worst:+.4f}'
              f'  ({"holds" if worst > -5e-3 else "wobbles"})')
        print(f'  per-realization crossing rate (mean over steps) = {float(result.crossing_rate.mean()):.3f}')
