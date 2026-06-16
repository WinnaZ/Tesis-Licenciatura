import random

from qiskit import QuantumCircuit, QuantumRegister

from algorithms.Algorithm import Algorithm
from models import RunHistory
from models.state import QuantumState
from utils.printers import print_histograma
from shell_aesthetics import Colors, cprint
from noise.Noise import Noise
from noise.IdentityNoise import IdentityNoise

# Deutsch-Jozsa determines in one oracle query whether f: {0,1}^n → {0,1}
# is constant or balanced.  Classical worst-case requires 2^(n-1)+1 queries.
#
# Mechanism: phase kickback + quantum interference.
#
# The circuit (ancilla-free equivalent):
#   |0⟩^n  ──  H^⊗n  ──  U_f  ──  H^⊗n  ──  measure
#
# U_f encodes the phase kickback result directly on the data register:
#   constant f : identity (global phase is unobservable)
#   balanced f(x) = x·s mod 2 : Z on qubit i for each s[i]=1
#
# After the final H^⊗n, constructive interference concentrates all amplitude
# at |0…0⟩ iff f is constant, and at |s⟩ iff f is balanced.


def random_balanced_string(n: int) -> list[int]:
    """Random non-zero binary string for the balanced oracle f(x) = x·s mod 2."""
    s = [0] * n
    while all(b == 0 for b in s):
        s = [random.randint(0, 1) for _ in range(n)]
    return s


class DeutschJozsa(Algorithm):
    name = 'deutschjozsa'
    """
    Implementation of the Deutsch-Jozsa algorithm.

    Determines in one oracle query whether f: {0,1}^n → {0,1} is constant
    (same output for all inputs) or balanced (0 for exactly half, 1 for the other).

    oracle_type: "constant_0" | "constant_1" | "balanced" (default)
    s: secret string for the balanced oracle (f(x) = x·s mod 2); random if omitted
    """

    CONSTANT_0 = "constant_0"
    CONSTANT_1 = "constant_1"
    BALANCED = "balanced"

    def __init__(
        self,
        n: int,
        m: str = BALANCED,
        s: list[int] | None = None,
        noise: Noise = IdentityNoise(),
    ):
        super().__init__(noise=noise)
        self.n = n
        _aliases = {
            "balanced":   self.BALANCED,
            "constant":   self.CONSTANT_0,
            "constant_0": self.CONSTANT_0,
            "constant_1": self.CONSTANT_1,
        }
        self.oracle_type = _aliases.get(str(m).lower(), self.BALANCED)
        self.s = (
            s if s is not None
            else (random_balanced_string(n) if self.oracle_type == self.BALANCED else None)
        )

    def oracle(self, circuit: QuantumCircuit, qbits: QuantumRegister) -> None:
        # Phase oracle on the data register (ancilla-free equivalent via phase kickback).
        # Constant f=0 or f=1: global phase ±1 → unobservable, no gates needed.
        # Balanced f(x)=x·s mod 2: Z on qubit i for each s[i]=1 flips the phase
        #   of every |x⟩ where x_i=1, giving overall factor (−1)^{x·s}.
        if self.oracle_type == self.BALANCED:
            for i, bit in enumerate(self.s):
                if bit:
                    circuit.z(qbits[i])

    def run(self, verbosity: int = 1) -> RunHistory:
        n = self.n
        run_history = self._record_history(n, 1)

        qbits = QuantumRegister(n)
        circuit = QuantumCircuit(qbits)

        # First Hadamard layer — uniform superposition over all 2^n inputs
        circuit.h(qbits)
        initial = QuantumState.from_circuit(circuit, n, label="initial")
        run_history.register_initial(initial)

        if verbosity >= 1:
            cprint([(Colors.TEAL, f"n={n}  oracle: {self._oracle_label()}\n")])

        # Oracle — encodes phase (−1)^{f(x)} on each |x⟩
        self.oracle(circuit, qbits)
        self.noise.apply(circuit, qbits)
        after_oracle = QuantumState.from_circuit(circuit, n, label="after oracle")

        # Second Hadamard layer — interference collapses state to |0…0⟩ or |s⟩
        circuit.h(qbits)
        final = QuantumState.from_circuit(circuit, n, label="final")

        run_history.register_step(after_oracle, final)

        is_constant = float(final.probabilities[0]) > 0.5
        result_str = "CONSTANT" if is_constant else "BALANCED"
        highlighted = [0] if is_constant else [self._s_index()]

        if verbosity >= 1:
            cprint([
                (Colors.FUCHSIA, "  result │ "),
                (Colors.RST,     f"f is {result_str}  "),
                (Colors.FUCHSIA, f"P(|{'0'*n}⟩) = {float(final.probabilities[0]):.4f}"),
            ])
        if verbosity >= 2:
            print_histograma(final, highlighted)

        return run_history

    def _oracle_label(self) -> str:
        if self.oracle_type == self.CONSTANT_0:
            return "constant (f=0)"
        if self.oracle_type == self.CONSTANT_1:
            return "constant (f=1)"
        s_str = "".join(str(b) for b in self.s)
        return f"balanced (s={s_str}, f(x)=x·s mod 2)"

    def _s_index(self) -> int:
        if self.s is None:
            return 0
        return sum(bit << i for i, bit in enumerate(self.s))
