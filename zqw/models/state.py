from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np
from qiskit.circuit import Gate
from qiskit.quantum_info import DensityMatrix, Statevector

from utils.coherence import entropic_coherence, l1_coherence, l1_coherence_of_amplitudes


class State(ABC):
    label: str

    @property
    @abstractmethod
    def probabilities(self) -> np.ndarray: ...

    @property
    def n_qubits(self) -> int:
        return int(math.log2(len(self.probabilities)))

    @property
    def n_states(self) -> int:
        return len(self.probabilities)

    def lightweight(self) -> "State":
        """The form of this state to retain when it is folded into an aggregate. Heavy states override this to shed their bulk,
        keeping only what any consumer actually reads back."""
        return self


class QuantumState(State):
    """
    Common interface for a quantum state produced by simulation. Never
    instantiated directly. Concrete subclasses are PureQuantumState
    (Statevector-backed: an amplitude per basis state) and MixedQuantumState
    (DensityMatrix-backed, once noise makes the state mixed: no single
    amplitude exists anymore, only a probability distribution). Each
    subclass overrides evolve() to say, for itself, what it becomes next.
    """

    def __repr__(self) -> str:
        pmax = float(self.probabilities.max())
        return f'{type(self).__name__}({self.label!r}, n={self.n_qubits}, pmax={pmax:.4f})'

    @property
    @abstractmethod
    def purity(self) -> float:
        """Tr(ρ²): 1.0 for a pure state, 1/N at the maximally mixed limit."""

    @property
    @abstractmethod
    def entropy(self) -> float:
        """Von Neumann entropy S(ρ) = -Tr(ρ log2 ρ), in bits."""

    @property
    @abstractmethod
    def l1_coherence(self) -> float:
        """Coherencia l1 normalizada: 1 en la superposicion uniforme, 0 sin
        elementos fuera de la diagonal. Hay que leerla mientras ρ existe,
        porque no se reconstruye ni de la diagonal ni de los autovalores."""

    @property
    def entropic_coherence(self) -> float:
        """Entropia relativa de coherencia, en bits.

        Concreta y no abstracta porque sale de dos cosas que todo QuantumState
        ya sabe dar, su diagonal y su entropia. Por eso tambien se puede leer
        de corridas guardadas antes de que la coherencia existiera.
        """
        return entropic_coherence(self.probabilities, self.entropy)

    @classmethod
    def from_circuit(cls, circuit, n_qubits: int, label: str = "") -> QuantumState:
        is_unitary = all(isinstance(inst.operation, Gate) for inst in circuit.data)
        if is_unitary:
            qi_state = Statevector.from_label('0' * n_qubits).evolve(circuit)
            return PureQuantumState(qi_state.data.copy(), label=label)
        qi_state = DensityMatrix.from_label('0' * n_qubits).evolve(circuit)
        return MixedQuantumState(qi_state.data.copy(), label=label)


@dataclass
class PureQuantumState(QuantumState):
    amplitudes: np.ndarray
    label: str = ""

    @property
    def probabilities(self) -> np.ndarray:
        return np.abs(self.amplitudes) ** 2

    @property
    def purity(self) -> float:
        return 1.0

    @property
    def entropy(self) -> float:
        return 0.0

    @property
    def l1_coherence(self) -> float:
        return l1_coherence_of_amplitudes(self.amplitudes)

    def as_mixed(self) -> MixedQuantumState:
        """Same physical state, represented as a (still-pure) density matrix
        ρ = |ψ⟩⟨ψ|, a representation change only, no circuit applied yet."""
        density_matrix = np.outer(self.amplitudes, np.conj(self.amplitudes))
        return MixedQuantumState(density_matrix, label=self.label)

    def evolve(self, circuit, label: str = "") -> QuantumState:
        """Advance by `circuit` as a pure state, unless it contains a
        non-unitary noise channel, then become mixed and let
        MixedQuantumState.evolve() take it from there."""
        if all(isinstance(instr.operation, Gate) for instr in circuit.data):
            qi_state = Statevector(self.amplitudes).evolve(circuit)
            return PureQuantumState(qi_state.data.copy(), label=label)
        return self.as_mixed().evolve(circuit, label=label)

    def normalize(self) -> PureQuantumState:
        norm = np.linalg.norm(self.amplitudes)
        return PureQuantumState(self.amplitudes / norm, label=self.label) if norm > 0 else self

    def lightweight(self) -> PureQuantumState:
        # A statevector is only 2ⁿ complex numbers, and plot_amplitud needs the
        # signed/complex values, so a pure state is kept whole even in an aggregate.
        return self


@dataclass
class MixedQuantumState(QuantumState):
    """A mixed state, optionally without its density matrix.

    When `density_matrix` is set, this is a full ρ: exact probabilities, purity,
    entropy, and it can be evolved. When it is None, this is a *populations-only*
    state: all that survives is a probability vector over the computational
    basis, plus (optionally) the purity/entropy scalars of the ρ it came from.
    This covers three things that are really the same object: a density matrix
    whose off-diagonal was discarded to save memory (see `lightweight()`), a
    shot histogram (`from_result`), and a single measured outcome. A
    populations-only state cannot be evolved, measurement already happened.
    """
    density_matrix: np.ndarray | None
    label: str = ""
    _probs: np.ndarray | None = None       # populated iff density_matrix is None
    _purity: float | None = None           # cached from ρ before it was dropped
    _entropy: float | None = None
    _l1_coherence: float | None = None

    @property
    def probabilities(self) -> np.ndarray:
        if self.density_matrix is None:
            return self._probs
        # Probabilidad del estado base i = parte real del elemento i de la diagonal.
        # .copy() is load-bearing: np.diag()/np.real() both return views into
        # density_matrix, so without it anything retaining this array would keep
        # the full O(4^n) matrix alive too.
        return np.real(np.diag(self.density_matrix)).copy()

    @property
    def amplitudes(self) -> np.ndarray:
        raise AttributeError(
            f'{type(self).__name__} has no amplitude, only a probability distribution'
        )

    @property
    def purity(self) -> float | None:
        if self.density_matrix is None:
            return self._purity
        return float(np.real(np.trace(self.density_matrix @ self.density_matrix)))

    @property
    def entropy(self) -> float | None:
        if self.density_matrix is None:
            return self._entropy
        eigvals = np.linalg.eigvalsh(self.density_matrix)
        eigvals = eigvals[eigvals > 1e-12]
        return float(-np.sum(eigvals * np.log2(eigvals)))

    @property
    def l1_coherence(self) -> float | None:
        # getattr y no self._l1_coherence: los pickles escritos antes de que
        # este campo existiera restauran un __dict__ que no lo tiene.
        if self.density_matrix is None:
            return getattr(self, '_l1_coherence', None)
        return l1_coherence(self.density_matrix)

    def evolve(self, circuit, label: str = "") -> MixedQuantumState:
        """Once mixed, always mixed: a DensityMatrix can absorb any further
        unitary or noise channel, so there's nothing to promote to."""
        if self.density_matrix is None:
            raise RuntimeError(
                'populations-only MixedQuantumState (no density matrix) cannot be evolved'
            )
        qi_state = DensityMatrix(self.density_matrix).evolve(circuit)
        return MixedQuantumState(qi_state.data.copy(), label=label)

    def lightweight(self) -> MixedQuantumState:
        """Same state, density matrix dropped, keeps only the probability vector
        and the purity/entropy scalars (read from ρ now, while it still exists)."""
        if self.density_matrix is None:
            return self
        return MixedQuantumState(None, self.label, _probs=self.probabilities,
                                 _purity=self.purity, _entropy=self.entropy,
                                 _l1_coherence=self.l1_coherence)

    @classmethod
    def from_result(cls, result, n_qubits: int, label: str = "") -> MixedQuantumState:
        """Populations-only state from a sampler result's measurement counts."""
        counts = result[0].data.meas.get_counts()
        total = sum(counts.values())
        probs = np.zeros(2 ** n_qubits)
        for bitstring, count in counts.items():
            probs[int(bitstring, 2)] = count / total
        return cls(None, label=label, _probs=probs)
