import math
from typing import NamedTuple

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime import SamplerV2
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

# en grover, pensamos en un plano generado por |w⟩ y |s'⟩ (el estado generado
#  por la superposicion de todos los estados MENOS el estado objetivo)
# |s'⟩ es |s⟩ SIN el componente de |w⟩ (renormalizado)
# podemos ver al el estado de superposicion inicial |s⟩ = sin(θ)|w⟩ + cos(θ)|s'⟩
# donde sin(θ) = 1/√8 (la amplitud de todos los estados, y en particular del marcado)

class Grover:
    """
    Implementation of Grover's algorithm for unstructured database search.

    The algorithm amplifies the amplitude of the marked state |w⟩ through repeated
    applications of the Grover operator G = D * O, where:
      - O is the oracle: flips the phase of the target state (reflection over |w⟩)
      - D is the diffusion operator: reflection over the uniform superposition state |s⟩

    Geometrically, each iteration rotates the state by an angle 2θ in the {|w⟩, |s'⟩} plane,
    where sin(θ) = 1/√N and N = 2^n. After k = π/4 * √N iterations, the probability
    of measuring the marked state is maximized (≈ 1).

    Unlike Grover_Theoretical, this version measures the final state using SamplerV2,
    which is compatible with real IBM quantum hardware.
    """

    class Result(NamedTuple):
        circuit: QuantumCircuit
        history: list

    def __init__(self, n: int, steps: int | None = None, shots: int = 1024):
        self.n = n
        self.steps = steps if steps else self._optimal_iterations(n)
        self.shots = shots

        # Local AerSimulator — same SamplerV2 interface, no account needed
        self.backend = AerSimulator()
        # --- Uncomment below to run on real IBM quantum hardware ---
        # from qiskit_ibm_runtime import QiskitRuntimeService
        # service = QiskitRuntimeService(channel="ibm_quantum_platform", token="YOUR_TOKEN")
        # self.backend = service.least_busy(operational=True, simulator=False, min_num_qubits=n)
        # ----------------------------------------------------------

    # El oraculo mas boludo. Marca el estado |1...1⟩
    # Se podria marcar otros negando qbits especificos (aplicando X gates)
    # Lo importante del oraculo es que marque el estado (los?) de interes,
    #  especificamente invirtiendo la fase respecto al resto (reflexion sobre eje Z).
    # La operacion es "simetrica" en todos los qubits (la diferencia entre control y
    #  target parece ser algo medio "legacy" de la interfaz estandar).
    # Esto es funcionalmente una generalizacion de CZ, aplicada multi-control.
    def oracle(self, circuit: QuantumCircuit, in_qbits: QuantumRegister):
        # circuit.x(in_qbits[0]) # esto para el estado 110 (notese que estan en little endian)
        circuit.mcp(math.pi, in_qbits[:-1], in_qbits[-1])
        # circuit.x(in_qbits[0]) # si se setean, despues tienen que deshacerse

    # Nota: el angulo entre los dos ejes de reflexion es 2θ
    # la "inversion sobre el promedio" es la descripcion en espacio de amplitud
    #  de una rotacion geometrica en el plano generado por los vectores
    #  objetivo (|w⟩) y el estado/vector generado por la superposicion (sin el obj.)

    # luego de k iteraciones, la amplitud del estado marcado es sin((2k+1)θ)

    # Nota: la difusion asume que todos los qubits se encuentran en superposicion uniforme
    #  (o sea, ya se aplico Hadamard).
    # La difusion necesita realizar una reflexion sobre |s⟩ (superposicion uniforme), donde |s⟩ = H|0⟩
    # Luego de marcar, debe volver a reflejar sobre X (flip) y re-aplicar Hadamard (vuelve a superposicion)
    def diffusion(self, circuit: QuantumCircuit, in_qbits: QuantumRegister):
        #IMPLEMENTAMOS H*G*H usando CZ en vez del Grover Operator
        # https://quantumcomputing.stackexchange.com/questions/40713/step-by-step-explanation-of-grover-diffusion-operator-quantum-circuit-for-2-qubi
        # esto es algo asi como H*X*CZ*X*H
        # mcp(pi) (multi-controlled phase) es una generalizacion multi-qubit de CZ (rotacion de fase)

        # Hadamard sobre todos los in_qbits.
        # Transforma de la base de superposicion a la base computacional.
        circuit.h(in_qbits)
        # Refleccion de cada qubit sobre X (o sea, bit flipping).
        # (pensar en la esfera de Bloch)
        circuit.x(in_qbits)
        # flipear la fase del estado |0...0⟩ negado
        # mcp(pi) flipea la fase de |1....1⟩, o sea me genera
        # la matriz: 2 |1> <1| - I
        circuit.mcp(math.pi, in_qbits[:-1], in_qbits[-1])
        circuit.x(in_qbits)
        # Salida del campo computacional.
        circuit.h(in_qbits)

    def _optimal_iterations(self, n: int) -> float:
        return round(math.pi / 4 * math.sqrt(2**n))

    def run(self) -> tuple[QuantumCircuit, list]:
        n = self.n
        steps = self.steps
        qbits_in = QuantumRegister(n)

        # Creo el Circuito
        circuit = QuantumCircuit(qbits_in)

        # aplico Hadamard en todos (estado inicial)
        circuit.h(qbits_in)

        # loop principal — construyo el circuito completo sin medir entre pasos
        for _ in range(steps):
            self.oracle(circuit, qbits_in)
            self.diffusion(circuit, qbits_in)

        # mido el estado final una sola vez (requerido por hardware real)
        circuit.measure_all()

        pm = generate_preset_pass_manager(backend=self.backend, optimization_level=1)
        isa_circuit = pm.run(circuit)

        sampler = SamplerV2(mode=self.backend)
        job = sampler.run([isa_circuit], shots=self.shots)
        counts = job.result()[0].data.meas.get_counts()

        # history contiene los counts del estado final (en vez de amplitudes por paso)
        history = [counts]
        return Grover.Result(circuit, history)