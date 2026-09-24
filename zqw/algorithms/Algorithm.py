from abc import ABC, abstractmethod

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime import SamplerV2
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

from models import RunHistory
from noise.Noise import Noise
from noise.IdentityNoise import IdentityNoise


class Algorithm(ABC):
    name: str

    def __init__(self, noise: Noise = IdentityNoise(), backend=None):
        if not isinstance(noise, Noise):
            raise TypeError(f'noise must be a Noise instance, did you mean {noise.__name__}()?' if isinstance(noise, type) else f'noise must be a Noise instance, got {type(noise).__name__}')
        self.noise = noise
        self.backend = backend or AerSimulator()

    def __repr__(self) -> str:
        fields = [f'{k}={getattr(self, k)}' for k in ('n', 'm', 'steps') if hasattr(self, k)]
        if not isinstance(self.noise, IdentityNoise):
            fields.append(f'noise={type(self.noise).__name__}({self.noise.delta})')
        return f'{type(self).__name__}({", ".join(fields)})'

    def _record_history(self, n_qubits: int, n_steps: int) -> RunHistory:
        return RunHistory(n_qubits, n_steps, algorithm_name=self.name, noise_type=type(self.noise).__name__, noise_delta=self.noise.delta)

    def _build_circuit(self) -> QuantumCircuit:
        raise NotImplementedError(f'{type(self).__name__} does not support _build_circuit')

    def with_steps(self, steps: int) -> 'Algorithm':
        raise NotImplementedError(f'{type(self).__name__} does not support with_steps')

    def reseed(self, seed) -> 'Algorithm':
        """Return an equivalent instance with fresh randomness. Stochastic
        algorithms override this so ensemble experiments can draw independent
        realizations from a single algorithm object."""
        raise NotImplementedError(f'{type(self).__name__} does not support reseed')

    def run_experimental(self, shots: int = 1024):
        circuit = self._build_circuit()
        circuit.measure_all()
        pm = generate_preset_pass_manager(backend=self.backend, optimization_level=1)
        isa_circuit = pm.run(circuit)
        sampler = SamplerV2(mode=self.backend)
        return sampler.run([isa_circuit], shots=shots).result()

    @abstractmethod
    def run(self, verbosity: int = 1) -> RunHistory: ...
