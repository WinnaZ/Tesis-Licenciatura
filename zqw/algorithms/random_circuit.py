"""Random circuit generator, following Vallejos, de Melo & Carlo
(Phys. Rev. A 104, 012602).

At each step a gate is sampled from a gate set (with optional per-gate weights)
and applied to qubit(s) chosen by a connectivity rule. The computational-basis
probability vector is recorded every `record_every` gates, so a run is a
`RunHistory` that plugs into `lorenz_curves` / `majorization` and, in bulk,
`majorization_ensemble`.
"""
from __future__ import annotations

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister

from algorithms.Algorithm import Algorithm
from models import RunHistory
from models.gate_sets import GateSet, resolve_gate_set
from models.state import QuantumState
from noise.Noise import Noise
from noise.IdentityNoise import IdentityNoise
from utils.printers import print_progress_bar

_CONNECTIVITY = ('rn', 'nn', 'ring', 'all')
_INITIAL = ('zero', 'random_product')


class RandomCircuit(Algorithm):
    name = 'random_circuit'

    def __init__(self, n: int, steps: int = 500, gate_set='Clifford',
                 connectivity: str = 'rn', initial_state: str = 'zero',
                 weights: dict = None, record_every: int = 25, seed: int = None,
                 noise: Noise = IdentityNoise(), backend=None):
        super().__init__(noise=noise, backend=backend)
        if connectivity not in _CONNECTIVITY:
            raise ValueError(f'connectivity must be one of {_CONNECTIVITY}, got {connectivity!r}')
        if initial_state not in _INITIAL:
            raise ValueError(f'initial_state must be one of {_INITIAL}, got {initial_state!r}')
        self.n = n
        self.steps = int(steps)
        self.gate_set: type[GateSet] = resolve_gate_set(gate_set)
        self.connectivity = connectivity
        self.initial_state = initial_state
        self.weights = weights
        self.record_every = max(1, int(record_every))
        self.seed = seed
        self.rng = np.random.default_rng(seed)

    def __repr__(self) -> str:
        return (f'RandomCircuit(n={self.n}, {self.gate_set.name}, {self.connectivity}, '
                f'{self.initial_state}, steps={self.steps})')

    # ---- sampling helpers ----
    def _pick_qubits(self, rng: np.random.Generator, arity: int) -> tuple[int, ...]:
        n = self.n
        if arity == 1:
            return (int(rng.integers(n)),)
        c = self.connectivity
        if c == 'nn':
            i = int(rng.integers(0, n - arity + 1))
            return tuple(range(i, i + arity))
        if c == 'ring':
            i = int(rng.integers(0, n))
            return tuple((i + k) % n for k in range(arity))
        q = tuple(int(x) for x in rng.choice(n, size=arity, replace=False))
        return tuple(sorted(q)) if c == 'all' else q

    def _prep(self, circuit: QuantumCircuit, qreg: QuantumRegister, rng: np.random.Generator) -> None:
        """Prepend the initial state. 'random_product' puts each qubit at a
        Haar-random point on the Bloch sphere: p0 = u uniform in [0,1] gives
        z = 2u-1 uniform on [-1,1], and phi uniform."""
        if self.initial_state != 'random_product':
            return
        for q in range(self.n):
            u, v = rng.random(), rng.random()
            circuit.u(2.0 * np.arccos(np.sqrt(u)), 2.0 * np.pi * v, 0.0, qreg[q])

    def _append_range(self, circuit, qreg, rng, count: int) -> None:
        for _ in range(count):
            gate = self.gate_set.sample(rng, self.weights)
            gate.apply(circuit, self._pick_qubits(rng, gate.arity), rng)

    # ---- Algorithm API ----
    def run(self, verbosity: int = 1) -> RunHistory:
        n, re = self.n, self.record_every
        rng = np.random.default_rng(self.seed)

        qreg = QuantumRegister(n)
        circuit = QuantumCircuit(qreg)
        self._prep(circuit, qreg, rng)

        n_records = -(-self.steps // re)   # ceil
        history = self._record_history(n, n_records)
        current = QuantumState.from_circuit(circuit, n, label='initial')
        history.register_initial(current)

        done = 0
        while done < self.steps:
            chunk = min(re, self.steps - done)
            pending = QuantumCircuit(qreg)
            self._append_range(pending, qreg, rng, chunk)
            self.noise.apply(pending, qreg)          # no-op for IdentityNoise
            current = current.evolve(pending, label=f'{done + chunk} gates')
            history.register_step(current)
            circuit.compose(pending, inplace=True)
            done += chunk
            if verbosity >= 2:
                print_progress_bar(done, self.steps, label=f'{self.gate_set.name} gates')
        if verbosity >= 2:
            print()
        return history

    def _build_circuit(self) -> QuantumCircuit:
        rng = np.random.default_rng(self.seed)
        qreg = QuantumRegister(self.n)
        circuit = QuantumCircuit(qreg)
        self._prep(circuit, qreg, rng)
        self._append_range(circuit, qreg, rng, self.steps)
        return circuit

    def _clone(self, **overrides) -> 'RandomCircuit':
        kw = dict(n=self.n, steps=self.steps, gate_set=self.gate_set,
                  connectivity=self.connectivity, initial_state=self.initial_state,
                  weights=self.weights, record_every=self.record_every,
                  seed=self.seed, noise=self.noise, backend=self.backend)
        kw.update(overrides)
        return RandomCircuit(**kw)

    def with_steps(self, steps: int) -> 'RandomCircuit':
        return self._clone(steps=steps)

    def reseed(self, seed) -> 'RandomCircuit':
        return self._clone(seed=seed)
