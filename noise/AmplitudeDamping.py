import numpy as np

from qiskit import QuantumCircuit

from noise.Noise import Noise
from qiskit.quantum_info import Kraus

# Amplitude damping models energy relaxation (T1 decay): spontaneous emission
# where the qubit decays from the excited |1⟩ to the ground |0⟩ state.
#
# Kraus operators:
#   K0 = [[1,       0      ]]   — no decay; |1⟩ amplitude is damped by sqrt(1-γ)
#        [[0, sqrt(1-γ)    ]]
#
#   K1 = [[0, sqrt(γ)      ]]   — decay event: |1⟩ → |0⟩
#        [[0,       0      ]]
#
# The exact quantum-trajectory jump probability is γ|β|² for |ψ⟩ = α|0⟩ + β|1⟩.
# Here we use a state-independent rate γ (Reset with probability γ), which is
# exact when the qubit is fully in |1⟩ and overestimates for |0⟩ by O(γ²).
# Averaged over many circuit repetitions this reproduces the correct T1-decay
# statistics in the regime γ ≪ 1.
#
# Reference: https://en.wikipedia.org/wiki/Amplitude_damping_channel


class AmplitudeDamping(Noise):
    def __init__(self, gamma: float):
        self.gamma = gamma
        self.K0 = np.array([[1, 0], [0, np.sqrt(1 - gamma)]], dtype=complex)
        self.K1 = np.array([[0, np.sqrt(gamma)], [0, 0]], dtype=complex)
        self.kraus_channel = Kraus([self.K0, self.K1])

    def apply(self, circuit: QuantumCircuit, qubits) -> None:
        for qubit in qubits:
            circuit.append(self.kraus_channel, [qubit])
