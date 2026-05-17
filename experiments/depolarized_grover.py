import math

import numpy as np

from algorithms.Grover import Grover, optimal_iterations, random_solutions
from experiments.experiment import Experiment
from models import RunHistory
from models.quantum_state import QuantumState
from noise.Depolarization import Depolarization


class DepolarizedGrover(Experiment):
    def __init__(self, n: int, s: int = 1024, m: int = 1, p: float = 0.01):
        self.n = n
        self.s = s
        self.m = m
        self.solutions = random_solutions(n, m)
        self.optimal_steps = optimal_iterations(n, m)
        self.noise = Depolarization(p)

    def run(self, verbosity: int = 1) -> RunHistory:
        N = 2**self.n
        history = RunHistory(self.n, self.optimal_steps)
        initial = QuantumState(np.full(N, 1 / math.sqrt(N)), label="initial")
        history.register_initial(initial)

        for k in range(1, self.optimal_steps + 1):
            result = Grover(
                self.n, steps=k,
                solutions=self.solutions,
                noise=self.noise,
            ).run_experimental(shots=self.s)
            state = QuantumState.from_primitive_result(result, n_qubits=self.n, label=f"step {k}")
            history.register_step(state)

        return history
