from abc import ABC, abstractmethod

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime import SamplerV2
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

from models import RunHistory


class Algorithm(ABC):
    name: str

    def __init__(self, backend=None):
        self.backend = backend or AerSimulator()

    @abstractmethod
    def run(self, verbosity: int = 1) -> RunHistory: ...

    def _build_circuit(self) -> QuantumCircuit:
        raise NotImplementedError(f'{type(self).__name__} does not support _build_circuit')

    def with_steps(self, steps: int) -> 'Algorithm':
        raise NotImplementedError(f'{type(self).__name__} does not support with_steps')

    def run_experimental(self, shots: int = 1024):
        circuit = self._build_circuit()
        circuit.measure_all()
        pm = generate_preset_pass_manager(backend=self.backend, optimization_level=1)
        isa_circuit = pm.run(circuit)
        sampler = SamplerV2(mode=self.backend)
        return sampler.run([isa_circuit], shots=shots).result()
