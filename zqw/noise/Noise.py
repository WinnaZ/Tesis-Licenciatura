from qiskit import QuantumCircuit


class Noise:
    def apply(self, circuit: QuantumCircuit, qubits) -> None:
        for qubit in qubits:
            circuit.append(self.kraus_channel, [qubit])
