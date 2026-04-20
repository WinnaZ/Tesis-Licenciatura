import math
import sys

import numpy as np

from algorithms.Grover import Grover
from experiments.experiment import Experiment
from models import RunHistory
from models.quantum_state import QuantumState
from shell_aesthetics import Colors, cprint

def _bar(prob: float, width: int = 24) -> str:
    filled = round(prob * width)
    return "█" * filled + "░" * (width - filled)

def _cute_print_shot(i: int, s: int, pad: int) -> None:
    cprint([(Colors.VIOLET, f"  shot {i + 1:{pad}}/{s}")], end="", flush=True)
    sys.stdout.write("\r")
    sys.stdout.flush()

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

    def __init__(self, n: int, s: int = 1024):
        self.n = n
        self.s = s  # number of separate single-shot runs per step
    

    def _optimal_iterations(self, n: int) -> float:
        return round(math.pi / 4 * math.sqrt(2**n))
    

    def run(self) -> RunHistory:
        n, s = self.n, self.s
        N = 2 ** n
        steps = self._optimal_iterations(n)

        marked_label = f"|{'1' * n}⟩"
        pad = len(str(s))
        self.run_history = RunHistory(n, steps)
        self.run_history.register_initial(QuantumState(np.full(N, 1 / math.sqrt(N)), label="initial"))

        for k in range(1, steps + 1):
            accumulated = np.zeros(N)
            for i in range(s):
                accumulated += Grover(n, steps=k).run_experimental().probabilities
                _cute_print_shot(i, s, pad)

            avg_probs = accumulated / s
            p_marked = float(avg_probs[N - 1])

            _cute_print_step(k, steps, marked_label, p_marked)

            self.run_history.register_step(QuantumState(np.sqrt(avg_probs), label=f"step {k}"))

        return self.run_history
