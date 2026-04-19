import math

import numpy as np

from algorithms.Grover_Experimental import Grover
from experiments.experiment import Experiment
from models import RunHistory
from shell_aesthetics import Colors, cprint

def _bar(prob: float, width: int = 24) -> str:
    filled = round(prob * width)
    return "█" * filled + "░" * (width - filled)

def _cute_print_shot(i: int, s: int, pad: int) -> None:
    cprint([(Colors.VIOLET, f"  shot {i + 1:{pad}}/{s}")], end="\r", flush=True)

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

    def run(self) -> RunHistory:
        n, s = self.n, self.s
        N = 2 ** n
        steps = round(math.pi / 4 * math.sqrt(N))

        marked_label = f"|{'1' * n}⟩"
        pad = len(str(s))
        step_amplitudes = []

        for k in range(1, steps + 1):
            accumulated = np.zeros(N)
            for i in range(s):
                measurement = Grover(n, steps=k, shots=1).run().steps[0].final_state
                for bitstring, count in measurement.counts.items():
                    accumulated[int(bitstring, 2)] += count
                _cute_print_shot(i, s, pad)

            avg_probs = accumulated / s
            p_marked = float(avg_probs[N - 1])

            _cute_print_step(k, steps, marked_label, p_marked)
            
            step_amplitudes.append(np.sqrt(avg_probs))

        return RunHistory.from_shots(n, step_amplitudes)
