"""Gate sets for random circuits.

Following Vallejos, de Melo & Carlo (Phys. Rev. A 104, 012602), which compares
three gate families. Their labels G1/G2/G3 are kept as aliases; the classes are
named for what the sets actually are:

  RealClifford  {CNOT, H, NOT}   real subgroup of the Clifford group   (G1)
  Clifford      {CNOT, H, S}     Clifford group generators             (G2)
  CliffordT     {CNOT, H, T}     Clifford + T, universal               (G3)

RealClifford and Clifford are non-universal and classically simulable
(Gottesman-Knill); CliffordT is universal. The paper's finding is that the
fluctuations of the Lorenz curves separate the two classes.

A `Gate` is one elementary operation, mirroring the `Noise` hierarchy: an ABC
with a uniform `apply(circuit, qubits, rng)` signature and one small subclass
per gate. Subclasses that do not need the rng ignore it (matchgate / diagonal
gates, added later, will draw their own random parameters through it).
"""
from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np
from qiskit import QuantumCircuit


class Gate(ABC):
    name: str
    arity: int

    @abstractmethod
    def apply(self, circuit: QuantumCircuit, qubits: tuple[int, ...], rng: np.random.Generator) -> None:
        ...

    def __repr__(self) -> str:
        return f'{type(self).__name__}()'


class HGate(Gate):
    name, arity = 'h', 1

    def apply(self, circuit, qubits, rng):
        circuit.h(qubits[0])


class XGate(Gate):
    name, arity = 'x', 1

    def apply(self, circuit, qubits, rng):
        circuit.x(qubits[0])


class SGate(Gate):
    name, arity = 's', 1

    def apply(self, circuit, qubits, rng):
        circuit.s(qubits[0])


class TGate(Gate):
    name, arity = 't', 1

    def apply(self, circuit, qubits, rng):
        circuit.t(qubits[0])


class CXGate(Gate):
    name, arity = 'cx', 2

    def apply(self, circuit, qubits, rng):
        circuit.cx(qubits[0], qubits[1])


class GateSet:
    """A named set of gates a random circuit samples from. Subclasses set the
    class attributes `name` and `gates`. There is no per-instance state, so the
    class itself is the value passed around, never instantiated.
    """
    name: str
    gates: tuple[Gate, ...]

    @classmethod
    def sample(cls, rng: np.random.Generator, weights: dict | None = None) -> Gate:
        w = np.array([(weights or {}).get(g.name, 1.0) for g in cls.gates], dtype=float)
        return cls.gates[rng.choice(len(cls.gates), p=w / w.sum())]

    @classmethod
    def gate_names(cls) -> tuple[str, ...]:
        return tuple(g.name for g in cls.gates)


class RealClifford(GateSet):
    """{CNOT, H, NOT}: the real-valued subgroup of the Clifford group (no phase
    gates). Non-universal, classically simulable. Paper label G1."""
    name = 'RealClifford'
    gates = (CXGate(), HGate(), XGate())


class Clifford(GateSet):
    """{CNOT, H, S}: generators of the Clifford group. Non-universal,
    classically simulable (Gottesman-Knill). Paper label G2."""
    name = 'Clifford'
    gates = (CXGate(), HGate(), SGate())


class CliffordT(GateSet):
    """{CNOT, H, T}: Clifford + T, the canonical universal fault-tolerant gate
    set. Universal. Paper label G3."""
    name = 'CliffordT'
    gates = (CXGate(), HGate(), TGate())


G1, G2, G3 = RealClifford, Clifford, CliffordT   # Vallejos et al. labels

GATE_SETS: dict[str, type[GateSet]] = {
    gs.name: gs for gs in (RealClifford, Clifford, CliffordT)
}
_ALIASES: dict[str, type[GateSet]] = {'G1': RealClifford, 'G2': Clifford, 'G3': CliffordT}


def resolve_gate_set(spec) -> type[GateSet]:
    if isinstance(spec, type) and issubclass(spec, GateSet) and spec is not GateSet:
        return spec
    if isinstance(spec, str):
        if spec in GATE_SETS:
            return GATE_SETS[spec]
        if spec in _ALIASES:
            return _ALIASES[spec]
    raise ValueError(
        f"unknown gate set {spec!r}; known: {', '.join(GATE_SETS)} (aliases G1/G2/G3)"
    )
