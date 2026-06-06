import math

import numpy as np

from algorithms.Grover import Grover, optimal_iterations, random_solutions
from utils.printers import print_step, print_histograma, print_initial, print_circuit
from experiments.experiment import Experiment
from models import RunHistory
from models.quantum_state import QuantumState
from noise.Noise import Noise
from noise.IdentityNoise import IdentityNoise


class GroverShots(Experiment):
    name = 'grover_shots'
    """
    Builds a Grover amplitude history by averaging s separate experimental runs per step.

    For each step k = 1 … optimal_steps, runs Grover(n, steps=k, shots=1) s times
    and averages the resulting probability distributions to derive amplitude approximations
    as sqrt(averaged_probability). Shot noise is preserved, so the resulting Lorenz curves
    show real experimental scatter.
    """

    def __init__(self, n: int, s: int = 1024, m: int = 1, noise: Noise = IdentityNoise()):
        self.n = n
        self.s = s
        self.m = m
        self.noise = noise
        self.solutions = random_solutions(n, m)
        self.steps = optimal_iterations(n, m)

    def run(self, verbosity: int = 1) -> RunHistory:
        n, s = self.n, self.s
        N = 2 ** n

        marked_label = " | ".join(
            f"|{''.join(str(b) for b in reversed(sol))}⟩"
            for sol in self.solutions
        )
        sol_indices = [sum(b << k for k, b in enumerate(sol)) for sol in self.solutions]

        initial = QuantumState(np.full(N, 1 / math.sqrt(N)), label="initial")
        self.run_history = RunHistory(n, self.steps)
        self.run_history.register_initial(initial)

        if verbosity >= 1:
            circuit, _ = Grover(n, steps=self.steps, solutions=self.solutions).grover_alorithm()
            print_circuit(circuit)
        if verbosity >= 2:
            print_initial(initial, sol_indices)

        for k in range(1, self.steps + 1):
            result = Grover(n, steps=k, solutions=self.solutions, noise=self.noise).run_experimental(shots=s)
            state = QuantumState.from_primitive_result(result, n_qubits=n, label=f"step {k}")
            p_marked = float(sum(state.probabilities[i] for i in sol_indices))
            if verbosity >= 1:
                print_step(k, self.steps, marked_label, p_marked)
            if verbosity >= 2:
                print_histograma(state, sol_indices)
            self.run_history.register_step(state)

        return self.run_history
