from qiskit import QuantumCircuit


class Noise:
    @property
    def delta(self) -> float:
        return getattr(self, 'alpha', 0.0)

    def apply(self, circuit: QuantumCircuit, qubits) -> None:
        for qubit in qubits:
            circuit.append(self.kraus_channel, [qubit])
