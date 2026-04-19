import math
from typing import NamedTuple

import numpy as np

from algorithms.Grover_Experimental import Grover
from experiments.experiment import Experiment
from shell_aesthetics import RST, TEAL, VIOLET, FUCHSIA

def _bar(prob: float, width: int = 24) -> str:
    filled = round(prob * width)
    return "█" * filled + "░" * (width - filled)


class GroverShots(Experiment):
    """
    Builds a Grover amplitude history by averaging s separate experimental runs per step.

    For each step k = 1 … optimal_steps, runs Grover(n, steps=k, shots=1) s times
    and averages the resulting probability distributions to derive amplitude approximations
    as sqrt(averaged_probability). Shot noise is preserved, so the resulting Lorenz curves
    show real experimental scatter.
    """

    class Result(NamedTuple):
        history: list

    def __init__(self, n: int, s: int = 1024):
        self.n = n
        self.s = s  # number of separate single-shot runs per step

    def run(self) -> Result:
        n, s = self.n, self.s
        N = 2 ** n
        steps = round(math.pi / 4 * math.sqrt(N))

        history = [np.full(N, 1 / math.sqrt(N))]

        marked_label = f"|{'1' * n}⟩"
        pad = len(str(s))

        for k in range(1, steps + 1):
            print(f"{TEAL}── Step {k}/{steps} {'─' * 28}{RST}")
            accumulated = np.zeros(N)
            for i in range(s):
                counts = Grover(n, steps=k, shots=1).run().history[0]
                for bitstring, count in counts.items():
                    accumulated[int(bitstring, 2)] += count
                print(f"  {VIOLET}shot {i + 1:{pad}}/{s}{RST}", end="\r", flush=True)
            avg_probs = accumulated / s
            p_marked = float(avg_probs[N - 1])
            print(
                f"  {FUCHSIA}diffusion │{RST} P({marked_label}) = {p_marked:.4f}  {FUCHSIA}{_bar(p_marked)}{RST}"
            )
            history.append([None, np.sqrt(avg_probs)])

        return GroverShots.Result(history=history)
