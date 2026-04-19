import math

import matplotlib.pyplot as plt
import numpy as np
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from qiskit.primitives import StatevectorSampler
from qiskit.quantum_info import Statevector

from qiskit.circuit.library import grover_operator, MCMTGate, ZGate

# en grover, pensamos en un plano generado por |w⟩ y |s'⟩ (el estado generado
#  por la superposicion de todos los estados MENOS el estado objetivo)
# |s'⟩ es |s⟩ SIN el componente de |w⟩ (renormalizado)
# podemos ver al el estado de superposicion inicial |s⟩ = sin(θ)|w⟩ + cos(θ)|s'⟩
# donde sin(θ) = 1/√8 (la amplitud de todos los estados, y en particular del marcado)

# El oraculo mas boludo. Marca el estado |1...1⟩
# Se podria marcar otros negando qbits especificos (aplicando X gates)
# Lo importante del oraculo es que marque el estado (los?) de interes,
#  especificamente invirtiendo la fase respecto al resto (reflexion sobre eje Z).
# La operacion es "simetrica" en todos los qubits (la diferencia entre control y 
#  target parece ser algo medio "legacy" de la interfaz estandar).
# Esto es funcionalmente una generalizacion de CZ, aplicada multi-control.
def oracle(circuit: QuantumCircuit, in_qbits: QuantumRegister):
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
def diffusion(circuit : QuantumCircuit, in_qbits: QuantumRegister):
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

def _optimal_iterations(n : int) -> float:
    return round(math.pi / 4 * math.sqrt(2**n))

def simple_grover(n : int) -> QuantumCircuit:
    optimal_iterations = _optimal_iterations(n)
    qbits_in = QuantumRegister(n)
    cbit_result = ClassicalRegister(n, 'result')

    circuit = QuantumCircuit(qbits_in, cbit_result)

    # aplico Hadamard en todos (estado inicial)
    circuit.h(qbits_in)

    # loop principal
    for _ in range(optimal_iterations):
        oracle(circuit, qbits_in)
        diffusion(circuit, qbits_in)
    
    circuit.measure(qbits_in, cbit_result)
    return circuit

# Boilerplate para correr y graficar
def run(qc: QuantumCircuit, n: int, optimal_iterations: float):
    sampler = StatevectorSampler()
    result = sampler.run([qc], shots=1024).result()
    counts = result[0].data.result.get_counts()

    labels = [format(i, f'0{n}b') for i in range(2**n)]
    target_key = '1' * n
    probs = [counts.get(lab, 0) / 1024 for lab in labels]
    colors = ['#e74c3c' if lab == target_key else '#3498db' for lab in labels]

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(labels, probs, color=colors)
    ax.set_xlabel('Estado')
    ax.set_ylabel('Probabilidad')
    ax.set_title(f'Grover: buscando |{target_key}⟩ ({n} qubits, {optimal_iterations} iteraciones)')
    ax.set_ylim(0, 1)
    ax.tick_params(axis='x', rotation=45)
    plt.tight_layout()
    plt.savefig('grover_manual_result.png', dpi=150)
    plt.show()

# n = 3
# run(simple_grover(n), n, _optimal_iterations(n))