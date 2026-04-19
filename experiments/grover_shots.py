import math
from typing import NamedTuple

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime import SamplerV2
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

from experiments.experiment import Experiment


def _oracle(circuit: QuantumCircuit, qbits: QuantumRegister):
    circuit.mcp(math.pi, qbits[:-1], qbits[-1])


def _diffusion(circuit: QuantumCircuit, qbits: QuantumRegister):
    circuit.h(qbits)
    circuit.x(qbits)
    circuit.mcp(math.pi, qbits[:-1], qbits[-1])
    circuit.x(qbits)
    circuit.h(qbits)


class GroverShots(Experiment):
    """
    Approximates a Grover amplitude history from repeated experimental measurements.

    For each step k = 1 … optimal_steps, runs the k-iteration Grover circuit s times
    (1024 shots each), pools the counts, and derives amplitude approximations as
    sqrt(pooled_probability). Returns a history compatible with lorenz_curves.
    """

    class Result(NamedTuple):
        history: list

    def __init__(self, n: int, s: int):
        self.n = n
        self.s = s
        self.backend = AerSimulator()

    def run(self) -> Result:
        n, s = self.n, self.s
        N = 2 ** n
        steps = round(math.pi / 4 * math.sqrt(N))
        qbits = QuantumRegister(n)

        history = [np.full(N, 1 / math.sqrt(N))]

        pm = generate_preset_pass_manager(backend=self.backend, optimization_level=1)
        sampler = SamplerV2(mode=self.backend)

        for k in range(1, steps + 1):
            circuit = QuantumCircuit(qbits)
            circuit.h(qbits)
            for _ in range(k):
                _oracle(circuit, qbits)
                _diffusion(circuit, qbits)
            circuit.measure_all()

            isa = pm.run(circuit)

            pooled: dict[str, int] = {}
            for _ in range(s):
                counts = sampler.run([isa], shots=1024).result()[0].data.meas.get_counts()
                for state, count in counts.items():
                    pooled[state] = pooled.get(state, 0) + count

            total = sum(pooled.values())
            probs = np.array([pooled.get(format(i, f'0{n}b'), 0) / total for i in range(N)])
            amplitudes = np.sqrt(probs)

            history.append([None, amplitudes])

        return GroverShots.Result(history=history)
