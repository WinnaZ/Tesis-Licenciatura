from abc import ABC, abstractmethod

from models import RunHistory


class Experiment(ABC):
    def _record_history(self, algo, n_qubits: int, n_steps: int) -> RunHistory:
        return RunHistory(n_qubits, n_steps,
                         algorithm_name=algo.name,
                         noise_type=type(algo.noise).__name__,
                         noise_delta=algo.noise.delta)

    @abstractmethod
    def run(self): ...
