import inspect

import numpy as np

from algorithms.Grover import Grover, optimal_iterations
from experiments.experiment import Experiment
from models.run_history import MultiRunHistory

from utils.majorization import p_min_advantage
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
        result = MultiRunHistory(p_min_advantage(self.n))
        result.marked_indices = self.sol_indices

        for i, delta in enumerate(self.delta_values):
            noise = self._noise_cls(**{self._noise_param: delta})
            _, history = Grover(
                n=self.n, steps=self.optimal_steps,
                solutions=self.solutions, noise=noise,
            ).grover_alorithm()
            # add() stores a lightened copy (density matrices dropped); `history`
            # and its full per-step ρ then fall out of scope and are collected
            # before the next δ.
            result.add(history)

            if verbosity >= 1:
                last = result.runs[-1]
                print_sweep_progress(i, len(self.delta_values), delta,
                                     result.pmax_of(last), result.arrow_broken_of(last))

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
