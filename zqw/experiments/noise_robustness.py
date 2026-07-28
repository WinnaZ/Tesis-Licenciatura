import inspect

import numpy as np

from algorithms.Grover import Grover, optimal_iterations
from experiments.experiment import Experiment
from models.run_history import MultiRunHistory

from utils.majorization import majorization_persistence, p_min_advantage
from utils.printers import print_sweep_progress


class NoiseRobustness(Experiment):
    name = 'noise_robustness'

    def __init__(self, n: int, noise: type,
                 delta_max: float = 0.004, delta_step: float = 1e-4):
        self.n = n
        self._noise_cls   = noise
        self._noise_param = list(inspect.signature(self._noise_cls.__init__).parameters.keys())[1]
        self.noise_type   = self._noise_cls.__name__
        self.delta_values = list(np.arange(0, delta_max + delta_step / 2, delta_step))
        mid = 2 ** (n - 1)
        self.solutions    = [[(mid >> k) & 1 for k in range(n)]]
        self.optimal_steps = optimal_iterations(n, 1)
        self.sol_indices  = [sum(b << k for k, b in enumerate(sol)) for sol in self.solutions]

    def run(self, verbosity: int = 1) -> MultiRunHistory:
        p_min = p_min_advantage(self.n)
        result = MultiRunHistory(p_min)

        for i, delta in enumerate(self.delta_values):
            noise = self._noise_cls(**{self._noise_param: delta})
            _, history = Grover(
                n=self.n, steps=self.optimal_steps,
                solutions=self.solutions, noise=noise,
            ).grover_alorithm()
            states = [history.initial_state] + [step.final_state for step in history.steps]
            probs_seq = [s.probabilities for s in states]
            m_values = [
                majorization_persistence(probs_seq[k - 1], probs_seq[k])
                for k in range(1, len(probs_seq))
            ]
            arrow_broken = any(m < 0 for m in m_values)
            pmax = float(sum(probs_seq[-1][idx] for idx in self.sol_indices))
            result.register(
                self.n, self.noise_type, delta, pmax, arrow_broken,
                m_values=m_values,
                purity=[s.purity for s in states],
                entropy=[s.entropy for s in states],
                probs_seq=probs_seq,
            )
            # `history` (and its per-step density matrices) falls out of scope
            # here and is garbage-collected before the next δ — nothing above
            # keeps a reference to it.

            if verbosity >= 1:
                print_sweep_progress(i, len(self.delta_values), delta, pmax, arrow_broken)

        if verbosity >= 1:
            print()
            self._print_summary(result)

        return result

    def _print_summary(self, result: MultiRunHistory) -> None:
        ratio: float | None = (
            result.delta_adv / result.delta_maj
            if result.delta_maj is not None and result.delta_maj != 0 and result.delta_adv is not None else None
        )
        fmt = lambda v: f'{v:.3f}' if v is not None else 'None'
        header = f"{'n':>3}  {'noise_type':<20}  {'p_min':>6}  {'δ_maj':>7}  {'δ_adv':>7}  {'ratio':>6}"
        row = (
            f"{result.n:>3}  {result.noise_type:<20}  {result.p_min:>6.3f}  "
            f"{fmt(result.delta_maj):>7}  {fmt(result.delta_adv):>7}  {f'{ratio:.1f}' if ratio is not None else 'N/A':>6}"
        )
        print(header)
        print(row)
