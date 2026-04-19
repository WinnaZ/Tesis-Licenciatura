import math
from typing import NamedTuple

import numpy as np

from algorithms.Grover_Experimental import Grover
from experiments.experiment import Experiment


class GroverShots(Experiment):
    """
    Builds a Grover amplitude history from single experimental runs per step.

    For each step k = 1 … optimal_steps, runs Grover(n, steps=k) once with s shots
    and derives amplitude approximations as sqrt(probability). Shot noise is preserved,
    so the resulting Lorenz curves show real experimental scatter.
    """

    class Result(NamedTuple):
        history: list

    def __init__(self, n: int, s: int = 1024):
        self.n = n
        self.s = s

    def run(self) -> Result:
        n, s = self.n, self.s
        N = 2 ** n
        steps = round(math.pi / 4 * math.sqrt(N))

        history = [np.full(N, 1 / math.sqrt(N))]

        for k in range(1, steps + 1):
            counts = Grover(n, steps=k, shots=s).run().history[0]
            total = sum(counts.values())
            probs = np.array([counts.get(format(i, f'0{n}b'), 0) / total for i in range(N)])
            history.append([None, np.sqrt(probs)])

        return GroverShots.Result(history=history)
