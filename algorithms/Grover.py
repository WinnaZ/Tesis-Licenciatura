import math
import random

from qiskit import QuantumCircuit, QuantumRegister
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime import SamplerV2
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

from shell_aesthetics import Colors, cprint
from models import RunHistory
from models.quantum_state import ClassicalState, QuantumState

# en grover, pensamos en un plano generado por |w⟩ y |s'⟩ (el estado generado
#  por la superposicion de todos los estados MENOS el estado objetivo)
# |s'⟩ es |s⟩ SIN el componente de |w⟩ (renormalizado)
# podemos ver al el estado de superposicion inicial |s⟩ = sin(θ)|w⟩ + cos(θ)|s'⟩
# donde sin(θ) = 1/√8 (la amplitud de todos los estados, y en particular del marcado)


def optimal_iterations(n: int, m: int = 1) -> int:
    return round(math.pi / 4 * math.sqrt(2**n / m))


def random_solutions(n: int, m: int) -> list[list[int]]:
    N = 2 ** n
    assert m <= N, "More solutions requested than states exist"
    indices = random.sample(range(N), m)
    to_bits = lambda idx: [(idx >> k) & 1 for k in range(n)]
    return [to_bits(idx) for idx in indices]


def _bar(prob: float, width: int = 24) -> str:
    filled = round(prob * width)
    return "█" * filled + "░" * (width - filled)


def _cute_verbose(i: int, steps: int, marked_label: str, p_ora: float, p_diff: float) -> None:
    cprint([
        (Colors.TEAL,    f"── Iteration {i + 1}/{steps} {'─' * 28}\n"),
        (Colors.VIOLET,  '  after oracle    │'),
        (Colors.RST,     f' P({marked_label}) = {p_ora:.4f}  '),
        (Colors.VIOLET,  f'{_bar(p_ora)}\n'),
        (Colors.FUCHSIA, '  after diffusion │'),
        (Colors.RST,     f' P({marked_label}) = {p_diff:.4f}  '),
        (Colors.FUCHSIA, _bar(p_diff)),
    ])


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
    """

    def __init__(self, n: int, m: int = 1, steps: int | None = None, shots=1, solutions: list[list[int]] | None = None):
        self.n = n
        self.m = m
        self.solutions = solutions if solutions is not None else self._random_solutions(n, m)
        self.steps = steps if steps else self._optimal_iterations(n, m)
        self.shots = shots

        # Local AerSimulator — same SamplerV2 interface, no account needed
        self.backend = AerSimulator()
        # --- Uncomment below to run on real IBM quantum hardware ---
        # from qiskit_ibm_runtime import QiskitRuntimeService
        # service = QiskitRuntimeService(channel="ibm_quantum_platform", token="YOUR_TOKEN")
        # self.backend = service.least_busy(operational=True, simulator=False, min_num_qubits=n)
        # ----------------------------------------------------------

    def _random_solutions(self, n: int, m: int) -> list[list[int]]:
        return random_solutions(n, m)

    # El oraculo marca los estados solución usando X gates para convertir
    # cada estado objetivo en |1…1⟩, aplica mcp(π), y deshace los X gates.
    def oracle(self, circuit: QuantumCircuit, in_qbits: QuantumRegister, solutions: list[list[int]]):
        for sol in solutions:
            zeros = [in_qbits[k] for k, b in enumerate(sol) if b == 0]
            if zeros:
                circuit.x(zeros)
            circuit.mcp(math.pi, in_qbits[:-1], in_qbits[-1])
            if zeros:
                circuit.x(zeros)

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

    def _optimal_iterations(self, n: int, m: int = 1) -> int:
        return optimal_iterations(n, m)
    

    def run(self) -> RunHistory:
        _, history = self.grover_alorithm(verbose=True)
        return history

    def grover_alorithm(self, verbose = False) -> RunHistory:
        n = self.n
        run_history = RunHistory(self.n, self.steps)

        qbits_in = QuantumRegister(n)
        circuit = QuantumCircuit(qbits_in)
        circuit.h(qbits_in)

        initial = QuantumState.from_circuit(circuit, n, label="initial")
        run_history.register_initial(initial)

        marked_label = " | ".join(
            f"|{''.join(str(b) for b in reversed(sol))}⟩"
            for sol in self.solutions
        )
        sol_indices = [sum(b << k for k, b in enumerate(sol)) for sol in self.solutions]

        if verbose:
            cprint([
                (Colors.TEAL,   f"n={n}  m={self.m}  steps={self.steps}  solution: {marked_label}\n"),
            ])

        for i in range(self.steps):

            self.oracle(circuit, qbits_in, self.solutions)
            after_oracle = QuantumState.from_circuit(circuit, n, label=f"step {i + 1}")

            self.diffusion(circuit, qbits_in)
            after_diffusion = QuantumState.from_circuit(circuit, n, label=f"step {i + 1}")

            run_history.register_step(after_oracle, after_diffusion)
            if verbose:
                p_ora  = float(sum(after_oracle.probabilities[i]     for i in sol_indices))
                p_diff = float(sum(after_diffusion.probabilities[i]  for i in sol_indices))
                _cute_verbose(i, self.steps, marked_label, p_ora, p_diff)

        return circuit, run_history

    def run_experimental(self, shots: int = 1) -> RunHistory:
        circuit, _ = self.grover_alorithm()

        circuit.measure_all()
        pm = generate_preset_pass_manager(backend=self.backend, optimization_level=1)
        isa_circuit = pm.run(circuit)

        sampler = SamplerV2(mode=self.backend)
        result = sampler.run([isa_circuit], shots=shots).result()
        # breakpoint()

        state = ClassicalState.from_result(result, n_qubits=self.n, label="final_state")

        return result
