import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel

from algorithms.Quantum.Grover import Grover, optimal_iterations, solution_bits
from experiments.experiment import Experiment
from models.run_history import MultiRunHistory, RunHistory
from models.state import MixedQuantumState
from utils.majorization import p_min_advantage
from utils.printers import ProgressPrinter, printer_for, robustness_summary, sweep_metric


class GateNoiseRobustness(Experiment):
    name = 'gate_noise_robustness'
    """
    iteration_noise_robustness, but the channel fires after every compiled gate instead of
    once per Grover iteration.

    Same sweep, same two thresholds, same plot. The only difference is where the
    noise goes: the circuit is compiled to u3 and cx and Aer attaches the error
    after each of them, so the damage grows with the gate count rather than with
    the iteration count. One multi-controlled gate alone costs O(n^2) cx, which
    is why the thresholds land two orders of magnitude lower.
    """

    def __init__(self, n: int, noise: type, delta_max: float = 0.004,
                 delta_step: float = 1e-4, compile_mode: str = 'whole',
                 lighten: bool = True, delta_min: float = 0.0):
        if compile_mode not in ('whole', 'blocks'):
            raise ValueError(f"compile_mode must be 'whole' or 'blocks', got {compile_mode!r}")
        self.compile_mode = compile_mode
        # lighten=False retiene la rho entera de cada paso, que es 4^n complejos
        # por paso y por delta. Ver la tabla de tamanos antes de usarlo.
        self.lighten = lighten
        self.n = n
        self._noise_cls   = noise
        self.noise_type   = noise.__name__
        # La grilla se arma desde cero y recien despues se corta en delta_min,
        # porque arange calcula inicio + i*paso y arrancarla en delta_min daria
        # flotantes distintos de los de la corrida entera.
        grilla = np.arange(0, delta_max + delta_step / 2, delta_step)
        self.delta_values = [d for d in grilla if d >= delta_min]
        mid = 2 ** (n - 1)
        self.solutions    = [solution_bits(mid, n)]
        self.sol_indices  = [mid]
        self.optimal_steps = optimal_iterations(n, 1)

    def _circuits(self) -> list[QuantumCircuit]:
        """One circuit per k, each ending in a density-matrix snapshot.

        Transpiled as a whole against a simulator carrying the noise model's
        basis, so the optimizer sees the entire k-iteration circuit, exactly as
        the published run did.
        """
        grover = Grover(n=self.n, steps=self.optimal_steps,
                        solutions=self.solutions, mcz='mcx')
        reference = AerSimulator(noise_model=self._noise_model(1e-3))
        circuits = []
        for k in range(self.optimal_steps + 1):
            circuit = QuantumCircuit(self.n)
            circuit.compose(grover.preparation_circuit(), inplace=True)
            for _ in range(k):
                circuit.compose(grover.iteration_circuit(), inplace=True)
            compiled = transpile(circuit, reference)
            compiled.save_density_matrix(label='rho')
            circuits.append(compiled)
        return circuits

    def _circuit(self) -> QuantumCircuit:
        """Preparation and k_opt Grover blocks, compiled, with rho after each step.

        Compiled in two pieces so the transpiler cannot cancel gates across an
        iteration boundary: under this model the surviving gates *are* the noise.
        """
        grover = Grover(n=self.n, steps=self.optimal_steps,
                        solutions=self.solutions, mcz='mcx')
        compile = lambda c: transpile(c, basis_gates=['u3', 'cx'], optimization_level=0)
        preparation, block = compile(grover.preparation_circuit()), compile(grover.iteration_circuit())

        circuit = QuantumCircuit(self.n)
        circuit.compose(preparation, inplace=True)
        circuit.save_density_matrix(label='rho0')
        for k in range(1, self.optimal_steps + 1):
            circuit.compose(block, inplace=True)
            circuit.save_density_matrix(label=f'rho{k}')
        return circuit

    # 'whole' compiles each k-iteration circuit as one unit against Aer's own
    # basis, which is what the published table did; 'blocks' compiles the
    # preparation and one Grover block separately at optimization_level 0 and
    # repeats the block, which is what grover_per_transpiled.ipynb mandates so
    # the transpiler cannot cancel gates across an iteration boundary.
    _ONE_QUBIT = {'whole': ['h', 'x', 'u3'], 'blocks': ['u3']}

    def _noise_model(self, delta: float) -> NoiseModel:
        model = NoiseModel()
        if delta > 0:
            noise = self._noise_cls(delta)
            model.add_all_qubit_quantum_error(noise.aer_error(1), self._ONE_QUBIT[self.compile_mode])
            model.add_all_qubit_quantum_error(noise.aer_error(2), ['cx'])
        return model

    def run(self, verbosity: int = 1) -> MultiRunHistory:
        result = MultiRunHistory(p_min_advantage(self.n), lighten=self.lighten)
        result.marked_indices = self.sol_indices
        result.pmax_mode = 'best'          # the paper maximizes over iterations
        result.rate_label = 'per-gate'     # so the plot labels its x axis right
        # delta lives in the simulator's noise model, so the circuits are built once
        whole = self.compile_mode == 'whole'
        circuits = self._circuits() if whole else [self._circuit()]
        out = printer_for(verbosity, ProgressPrinter, total=len(self.delta_values),
                          metric=sweep_metric(result))

        for i, delta in enumerate(self.delta_values):
            simulator = AerSimulator(method='density_matrix',
                                     noise_model=self._noise_model(delta))
            data = simulator.run([c.copy() for c in circuits]).result()
            rho = ((lambda k: data.data(k)['rho']) if whole
                   else (lambda k: data.data(0)[f'rho{k}']))

            history = RunHistory(self.n, self.optimal_steps, algorithm_name=Grover.name,
                                 noise_type=self.noise_type, noise_delta=float(delta))
            for k in range(self.optimal_steps + 1):
                # el estado se arma con la rho entera; MultiRunHistory decide si
                # la conserva o la reduce a probabilidades, pureza, entropia y
                # coherencia, que son los escalares que hay que leer de rho
                # mientras existe
                state = MixedQuantumState(np.asarray(rho(k), dtype=complex), f'step {k}')
                history.register_initial(state) if k == 0 else history.register_step(state)
            result.add(history)
            out.step(i + 1, delta, result.runs[-1])

        out.summary(*robustness_summary(result, decimals=5))
        # el circuito logico, no el transpilado, igual que run grover. El
        # transpilado a n=7 son miles de compuertas
        out.circuit(Grover(n=self.n, steps=self.optimal_steps,
                           solutions=self.solutions, mcz='mcx')._build_circuit())
        return result
