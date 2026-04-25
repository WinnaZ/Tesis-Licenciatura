import math

import numpy as np

from algorithms.Grover import Grover, optimal_iterations, random_solutions
from experiments.experiment import Experiment
from models import RunHistory
from models.quantum_state import QuantumState
from shell_aesthetics import Colors, cprint

def _bar(prob: float, width: int = 24) -> str:
    filled = round(prob * width)
    return "█" * filled + "░" * (width - filled)

def _cute_print_step(k: int, steps: int, marked_label: str, p_marked: float) -> None:
    cprint([(Colors.TEAL, f"── Step {k}/{steps} {'─' * 28}")])
    cprint([
        (Colors.FUCHSIA, '  final │'),
        (Colors.RST,     f' P({marked_label}) = {p_marked:.4f}  '),
        (Colors.FUCHSIA, _bar(p_marked)),
    ])


class GroverShots(Experiment):
    """
    Builds a Grover amplitude history by averaging s separate experimental runs per step.

    For each step k = 1 … optimal_steps, runs Grover(n, steps=k, shots=1) s times
    and averages the resulting probability distributions to derive amplitude approximations
    as sqrt(averaged_probability). Shot noise is preserved, so the resulting Lorenz curves
    show real experimental scatter.
    """

    def __init__(self, n: int, s: int = 1024, m: int = 1):
        self.n = n
        self.s = s
        self.m = m
        self.solutions = random_solutions(n, m)
        self.steps = optimal_iterations(n, m)

    def run(self) -> RunHistory:
        n, s = self.n, self.s
        N = 2 ** n

        marked_label = " | ".join(
            f"|{''.join(str(b) for b in reversed(sol))}⟩"
            for sol in self.solutions
        )
        sol_indices = [sum(b << k for k, b in enumerate(sol)) for sol in self.solutions]

        self.run_history = RunHistory(n, self.steps)
        self.run_history.register_initial(QuantumState(np.full(N, 1 / math.sqrt(N)), label="initial"))

        for k in range(1, self.steps + 1):
            result = Grover(n, steps=k, solutions=self.solutions).run_experimental(shots=s)
            state = QuantumState.from_primitive_result(result, n_qubits=n, label=f"step {k}")
            p_marked = float(sum(state.probabilities[i] for i in sol_indices))
            _cute_print_step(k, self.steps, marked_label, p_marked)
            self.run_history.register_step(state)

        return self.run_history
