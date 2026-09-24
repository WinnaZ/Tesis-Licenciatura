import copy

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister

from algorithms.Algorithm import Algorithm
from models import RunHistory
from models.gate_sets import GateSet, resolve_gate_set
from models.state import QuantumState
from noise.Noise import Noise
from noise.IdentityNoise import IdentityNoise
from utils.printers import print_progress_bar

# Circuitos aleatorios como en el paper de Vallejos, de Melo y Carlo
# (Phys. Rev. A 104, 012602).
#
# La idea: en cada paso sorteamos una compuerta del gate set y la aplicamos
# sobre uno o dos qubits elegidos al azar. Cada tanto guardamos el estado y
# despues miramos las curvas de Lorenz de las probabilidades en la base
# computacional. Segun el paper, las fluctuaciones de esas curvas distinguen
# un gate set universal (Clifford+T) de uno que no lo es (Clifford).

CONNECTIVITIES = ('rn', 'nn', 'ring', 'all')
INITIAL_STATES = ('zero', 'random_product')


class RandomCircuit(Algorithm):
    name = 'random_circuit'
    """
    Circuito aleatorio de n qubits con `steps` compuertas.

    gate_set:      'RealClifford', 'Clifford', 'CliffordT' (o G1, G2, G3 como en el paper)
    connectivity:  que qubits puede agarrar una compuerta de 2 qubits
                     'rn'    cualquier par, en cualquier orden
                     'all'   cualquier par, pero el control siempre es el de indice menor
                     'nn'    vecinos en una cadena (qubit i con i+1)
                     'ring'  vecinos en un anillo (el ultimo tambien con el primero)
    initial_state: 'zero' arranca en |0...0⟩, 'random_product' en un producto de qubits al azar
    weights:       peso de cada compuerta, ej. {'t': 0.5}. None = todas con el mismo peso
    record_every:  cada cuantas compuertas guardamos el estado en el RunHistory
    seed:          con la misma seed sale el mismo circuito
    """

    def __init__(self, n: int, steps: int = 500, gate_set='Clifford',
                 connectivity: str = 'rn', initial_state: str = 'zero',
                 weights: dict | None = None, record_every: int = 25, seed: int | None = None,
                 noise: Noise = IdentityNoise(), backend=None):
        super().__init__(noise=noise, backend=backend)
        if connectivity not in CONNECTIVITIES:
            raise ValueError(f'connectivity must be one of {CONNECTIVITIES}, got {connectivity!r}')
        if initial_state not in INITIAL_STATES:
            raise ValueError(f'initial_state must be one of {INITIAL_STATES}, got {initial_state!r}')
        self.n = n
        self.steps = int(steps)
        self.gate_set: type[GateSet] = resolve_gate_set(gate_set)
        self.connectivity = connectivity
        self.initial_state = initial_state
        self.weights = weights
        self.record_every = max(1, int(record_every))
        self.seed = seed

    def __repr__(self) -> str:
        fields = [f'n={self.n}', self.gate_set.name, self.connectivity, self.initial_state, f'steps={self.steps}']
        if not isinstance(self.noise, IdentityNoise):
            fields.append(f'noise={type(self.noise).__name__}({self.noise.delta})')
        return f'RandomCircuit({", ".join(fields)})'

    def _pick_qubits(self, rng: np.random.Generator, arity: int) -> tuple[int, ...]:
        n = self.n
        if arity == 1:
            return (int(rng.integers(n)),)

        if self.connectivity == 'nn':
            first = int(rng.integers(0, n - arity + 1))
            return tuple(range(first, first + arity))

        if self.connectivity == 'ring':
            first = int(rng.integers(0, n))
            return tuple((first + k) % n for k in range(arity))

        qubits = tuple(int(q) for q in rng.choice(n, size=arity, replace=False))
        if self.connectivity == 'all':
            qubits = tuple(sorted(qubits))
        return qubits

    def _prepare_initial_state(self, circuit: QuantumCircuit, qbits: QuantumRegister, rng: np.random.Generator):
        if self.initial_state == 'zero':
            return

        # Cada qubit va a un punto uniforme de la esfera de Bloch.
        # pero opsy: no alcanza con sortear theta uniforme, eso amontona puntos en los polos.
        # Lo que tiene que ser uniforme es cos(theta) en [-1, 1].
        # Si P(|0⟩) = cos²(theta/2) = u con u uniforme en [0, 1],
        # entonces cos(theta) = 2u - 1, que es justo lo que queremos.
        # La fase phi si puede ser uniforme en [0, 2pi).
        for q in range(self.n):
            u, v = rng.random(), rng.random()
            theta = 2 * np.arccos(np.sqrt(u))
            phi = 2 * np.pi * v
            circuit.u(theta, phi, 0.0, qbits[q])

    def _add_random_gates(self, circuit: QuantumCircuit, rng: np.random.Generator, count: int):
        for _ in range(count):
            gate = self.gate_set.sample(rng, self.weights)
            gate.apply(circuit, self._pick_qubits(rng, gate.arity), rng)

    def run(self, verbosity: int = 1) -> RunHistory:
        n = self.n
        rng = np.random.default_rng(self.seed)

        qbits = QuantumRegister(n)
        circuit = QuantumCircuit(qbits)
        self._prepare_initial_state(circuit, qbits, rng)

        # un registro cada record_every compuertas, y uno mas si sobran compuertas al final
        n_records = self.steps // self.record_every
        if self.steps % self.record_every != 0:
            n_records += 1
        run_history = self._record_history(n, n_records)

        current_state = QuantumState.from_circuit(circuit, n, label='initial')
        run_history.register_initial(current_state)

        # Igual que en Grover, evolucionamos el estado de a pedazos
        # en vez de re-simular todo el circuito cada vez que guardamos.
        gates_done = 0
        while gates_done < self.steps:
            block_size = min(self.record_every, self.steps - gates_done)
            block = QuantumCircuit(qbits)
            self._add_random_gates(block, rng, block_size)
            # Custom Noise!!
            self.noise.apply(block, qbits)

            gates_done += block_size
            current_state = current_state.evolve(block, label=f'{gates_done} gates')
            run_history.register_step(current_state)
            circuit.compose(block, inplace=True)

            if verbosity >= 1:
                print_progress_bar(gates_done, self.steps, label=f'{self.gate_set.name} gates')
        if verbosity >= 1:
            print()
        return run_history

    def _build_circuit(self) -> QuantumCircuit:
        # misma seed que run(), asi que sale el mismo circuito
        rng = np.random.default_rng(self.seed)
        qbits = QuantumRegister(self.n)
        circuit = QuantumCircuit(qbits)
        self._prepare_initial_state(circuit, qbits, rng)
        self._add_random_gates(circuit, rng, self.steps)
        return circuit

    def with_steps(self, steps: int) -> 'RandomCircuit':
        other = copy.copy(self)
        other.steps = int(steps)
        return other

    # majorization_ensemble usa esto para sacar muchas realizaciones del mismo circuito
    def reseed(self, seed) -> 'RandomCircuit':
        other = copy.copy(self)
        other.seed = seed
        return other
