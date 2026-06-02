import math

import numpy as np

from algorithms.Grover import Grover, optimal_iterations, random_solutions
from experiments.experiment import Experiment
from models import RunHistory
from models.quantum_state import QuantumState
from noise.Depolarization import Depolarization
from utils.printers import print_step, print_histograma, print_initial, print_rep_progress


class DepolarizedGrover(Experiment):
    def __init__(self, n: int, s: int = 1024, m: int = 1, p: float = 0.01, solutions: list | None = None):
        self.n = n
        self.s = s
        self.m = m
        self.solutions = solutions if solutions is not None else random_solutions(n, m)
        self.optimal_steps = optimal_iterations(n, m)
        self.noise = Depolarization(p)

    def run(self, verbosity: int = 1) -> RunHistory:
        N = 2**self.n

        marked_label = " | ".join(
            f"|{''.join(str(b) for b in reversed(sol))}⟩"
            for sol in self.solutions
        )
        sol_indices = [sum(b << k for k, b in enumerate(sol)) for sol in self.solutions]

        history = RunHistory(self.n, self.optimal_steps)
        initial = QuantumState(np.full(N, 1 / math.sqrt(N)), label="initial")
        history.register_initial(initial)

        if verbosity >= 1:
            from utils.printers import print_circuit
            circuit, _ = Grover(self.n, steps=self.optimal_steps, solutions=self.solutions).grover_alorithm()
            print_circuit(circuit)
        if verbosity >= 2:
            print_initial(initial, sol_indices)

        for k in range(1, self.optimal_steps + 1):
            if verbosity >= 1:
                print('\033[?25l', end='', flush=True)
            result = Grover(
                    self.n, steps=k,
                    solutions=self.solutions,
                    noise=self.noise,
                ).run_experimental(shots=self.s)
            if verbosity >= 1:
                print('\033[?25h', end='', flush=True)
            state = QuantumState.from_primitive_result(result, self.n, label=f"step {k}")
            p_marked = float(sum(state.probabilities[i] for i in sol_indices))
            if verbosity >= 1:
                print('\r\033[K', end='', flush=True)
                print_step(k, self.optimal_steps, marked_label, p_marked)
            if verbosity >= 2:
                print_histograma(state, sol_indices)
            history.register_step(state)

        return history
