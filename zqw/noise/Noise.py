from qiskit import QuantumCircuit
from qiskit_aer.noise import QuantumError


class Noise:
    """
    A channel, defined once by its Kraus operators.

    Subclasses supply `kraus_channel` and the rate they are parameterised by.
    Everything below is that same channel handed to whoever needs it, so a
    subclass only overrides a method when its own parametrisation disagrees
    with the one being asked for.
    """

    @property
    def delta(self) -> float:
        return getattr(self, 'alpha', 0.0)

    def apply(self, circuit: QuantumCircuit, qubits) -> None:
        """Write the channel into the circuit, once on each qubit."""
        for qubit in qubits:
            circuit.append(self.kraus_channel, [qubit])

    # --- the same channel, as Aer's own noise module builds it ---
    # The per-gate experiment is a statement about Aer's gate-level noise model,
    # so it asks for Aer's constructors rather than reusing the Kraus operators
    # above. Each channel names its own; they agree with our operators at the
    # same alpha, except depolarization, which Aer parameterises differently.

    def aer_single(self) -> QuantumError:
        """Aer's own one-qubit error for this channel."""
        raise NotImplementedError(
            f'{type(self).__name__} has no Aer equivalent, so it cannot be used '
            'with the per-gate noise model'
        )

    def aer_error(self, num_qubits: int = 1) -> QuantumError:
        """Aer's error for a gate spanning `num_qubits`.

        A multi-qubit gate takes one independent copy of the local channel per
        qubit. Depolarization is the exception and overrides this.
        """
        single = self.aer_single()
        error = single
        for _ in range(num_qubits - 1):
            error = error.tensor(single)
        return error
