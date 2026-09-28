import inspect

import numpy as np

from algorithms.Quantum.Grover import Grover, optimal_iterations, solution_bits, solution_index
from experiments.experiment import Experiment
from models.run_history import MultiRunHistory

from utils.majorization import p_min_advantage
from utils.printers import print_sweep_progress, print_robustness_summary


class IterationNoiseRobustness(Experiment):
    name = 'iteration_noise_robustness'

    def __init__(self, n: int, noise: type, delta_max: float = 0.004,
                 delta_step: float = 1e-4, lighten: bool = True,
                 delta_min: float = 0.0):
        # lighten=False retiene la rho entera de cada paso, que son 4^n
        # complejos por paso y por delta. Ver la tabla de tamanos antes de usarlo.
        self.lighten = lighten
        self.n = n
        self._noise_cls   = noise
        self._noise_param = list(inspect.signature(self._noise_cls.__init__).parameters.keys())[1]
        self.noise_type   = self._noise_cls.__name__
        # La grilla se arma siempre desde cero y recien despues se corta en
        # delta_min. arange calcula inicio + i*paso, asi que arrancarla en
        # delta_min daria flotantes distintos de los de la corrida entera y
        # un tramo asi no pega con uno ya guardado.
        grilla = np.arange(0, delta_max + delta_step / 2, delta_step)
        self.delta_values = [d for d in grilla if d >= delta_min]
        mid = 2 ** (n - 1)
        self.solutions    = [solution_bits(mid, n)]
        self.optimal_steps = optimal_iterations(n, 1)
        self.sol_indices  = [solution_index(sol) for sol in self.solutions]

    def run(self, verbosity: int = 1) -> MultiRunHistory:
        result = MultiRunHistory(p_min_advantage(self.n), lighten=self.lighten)
        result.marked_indices = self.sol_indices

        for i, delta in enumerate(self.delta_values):
            noise = self._noise_cls(**{self._noise_param: delta})
            _, history = Grover(
                n=self.n, steps=self.optimal_steps,
                solutions=self.solutions, noise=noise,
            ).grover_alorithm()
            # el barrido solo lee final_state, asi que el estado post-oraculo
            # se tira aca y no en Grover, donde lo necesitan las animaciones
            history.drop_substeps()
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
            print_robustness_summary(result, decimals=3)

        return result
