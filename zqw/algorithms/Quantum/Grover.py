import math
import random

from qiskit import QuantumCircuit, QuantumRegister

from algorithms.Algorithm import Algorithm
from models import RunHistory
from models.state import QuantumState
from utils.printers import Printer, StepPrinter, printer_for
from shell_aesthetics import Colors
from noise.Noise import Noise
from noise.IdentityNoise import IdentityNoise

# en grover, pensamos en un plano generado por |w⟩ y |s'⟩ (el estado generado
#  por la superposicion de todos los estados MENOS el estado objetivo)
# |s'⟩ es |s⟩ SIN el componente de |w⟩ (renormalizado)
# podemos ver al el estado de superposicion inicial |s⟩ = sin(θ)|w⟩ + cos(θ)|s'⟩
# donde sin(θ) = 1/√8 (la amplitud de todos los estados, y en particular del marcado)


def optimal_iterations(n: int, m: int = 1) -> int:
    return math.floor(math.pi / 4 * math.sqrt(2**n / m))


# Un estado marcado se escribe de dos maneras, como indice de la base
# computacional o como la lista de bits que el oraculo necesita para saber
# sobre que qubits poner sus X. bit k del indice = qubit k (little-endian),
# que es la convencion con la que qiskit ordena los qubits.

def solution_bits(index: int, n: int) -> list[int]:
    return [(index >> k) & 1 for k in range(n)]


def solution_index(bits: list[int]) -> int:
    return sum(b << k for k, b in enumerate(bits))


def random_solutions(n: int, m: int) -> list[list[int]]:
    N = 2 ** n
    assert m <= N, "More solutions requested than states exist"
    return [solution_bits(idx, n) for idx in random.sample(range(N), m)]




class Grover(Algorithm):
    name = 'grover'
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

    def __init__(self, n: int, m: int = 1, steps: int | None = None, shots=1, solutions: list[list[int]] | None = None, noise: Noise = IdentityNoise(), backend=None, mcz: str = 'mcp'):
        super().__init__(noise=noise, backend=backend)
        self.n = n
        self.m = m
        self.solutions = solutions if solutions is not None else self._random_solutions(n, m)
        self.steps = steps if steps is not None else self._optimal_iterations(n, m)
        self.shots = shots
        if mcz not in ('mcp', 'mcx'):
            raise ValueError(f"mcz must be 'mcp' or 'mcx', got {mcz!r}")
        self.mcz = mcz

    # Oraculo y difusion usan la misma reflexion de fase multi-controlada.
    # mcp(pi) la pide directamente; h-mcx-h la arma conjugando un Toffoli
    # generalizado. El unitario es el mismo pero el transpilador las sintetiza
    # distinto, asi que cambia cuantas compuertas elementales quedan y, cuando
    # el ruido va por compuerta, cambia los umbrales alrededor de un 15%.
    # gate_noise_robustness pide 'mcx', que es la descomposicion del paper.
    def _multi_controlled_z(self, circuit: QuantumCircuit, in_qbits: QuantumRegister):
        if self.mcz == 'mcp':
            circuit.mcp(math.pi, in_qbits[:-1], in_qbits[-1])
            return
        circuit.h(in_qbits[-1])
        circuit.mcx(list(in_qbits[:-1]), in_qbits[-1])
        circuit.h(in_qbits[-1])

    def _random_solutions(self, n: int, m: int) -> list[list[int]]:
        return random_solutions(n, m)

    # El oraculo marca los estados solución usando X gates para convertir
    # cada estado objetivo en |1…1⟩, aplica mcp(π), y deshace los X gates.
    def oracle(self, circuit: QuantumCircuit, in_qbits: QuantumRegister, solutions: list[list[int]]):
        for sol in solutions:
            zeros = [in_qbits[k] for k, b in enumerate(sol) if b == 0]
            if zeros:
                circuit.x(zeros)
            self._multi_controlled_z(circuit, in_qbits)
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
        # la reflexion multi-controlada flipea la fase de |1....1⟩, o sea me
        # genera la matriz: 2 |1> <1| - I
        self._multi_controlled_z(circuit, in_qbits)
        circuit.x(in_qbits)
        # Salida del campo computacional.
        circuit.h(in_qbits)

    def _optimal_iterations(self, n: int, m: int = 1) -> int:
        return optimal_iterations(n, m)

    def run(self, verbosity: int = 1) -> RunHistory:
        out = printer_for(verbosity, StepPrinter,
                          title='Iteration', total=self.steps, marked=self.sol_indices,
                          rows={'after oracle': Colors.VIOLET, 'after diffusion': Colors.FUCHSIA},
                          metric=self._p_marked)
        circuit, history = self.grover_alorithm(out)
        out.circuit(circuit)
        return history

    def grover_alorithm(self, out: Printer = Printer()) -> RunHistory:
        n = self.n
        run_history = self._record_history(self.n, self.steps)

        qbits_in = QuantumRegister(n)
        circuit = QuantumCircuit(qbits_in)
        circuit.h(qbits_in)

        # current_state se evoluciona paso a paso (evolve() de QuantumState),
        # en vez de re-simular todo el circuito acumulado en cada extraccion.
        current_state = QuantumState.from_circuit(circuit, n, label="initial")
        run_history.register_initial(current_state)

        out.header(f'n={n}', f'm={self.m}', f'steps={self.steps}', f'solution: {self._marked_label}')

        for i in range(self.steps):

            oracle_step = QuantumCircuit(qbits_in)
            self.oracle(oracle_step, qbits_in, self.solutions)
            circuit.compose(oracle_step, inplace=True)
            current_state = current_state.evolve(oracle_step, label=f"step {i + 1}")
            after_oracle = current_state

            diffusion_step = QuantumCircuit(qbits_in)
            self.diffusion(diffusion_step, qbits_in)
            # Custom Noise!!
            self.noise.apply(diffusion_step, qbits_in)
            circuit.compose(diffusion_step, inplace=True)
            current_state = current_state.evolve(diffusion_step, label=f"step {i + 1}")
            after_diffusion = current_state

            run_history.register_step(after_oracle, after_diffusion)
            out.step(i + 1, after_oracle, after_diffusion)

        return circuit, run_history

    @property
    def _marked_label(self) -> str:
        return " | ".join(f"|{''.join(str(b) for b in reversed(sol))}⟩" for sol in self.solutions)

    def _p_marked(self, state) -> tuple[str, float]:
        """Lo que el printer muestra de cada estado, la probabilidad de caer en un marcado."""
        p = float(sum(state.probabilities[i] for i in self.sol_indices))
        return f'P({self._marked_label}) = {p:.4f}', p

    def _build_circuit(self) -> QuantumCircuit:
        circuit, _ = self.grover_alorithm()
        return circuit

    def with_steps(self, steps: int) -> 'Grover':
        return Grover(self.n, m=self.m, steps=steps, solutions=self.solutions,
                      noise=self.noise, mcz=self.mcz)

    @property
    def sol_indices(self) -> list[int]:
        """Los estados marcados como indices de la base."""
        return [solution_index(sol) for sol in self.solutions]

    # Los dos pedazos del circuito por separado, sin ruido y sin simular nada.
    # grover_alorithm() los encadena y evoluciona el estado paso a paso; quien
    # necesite compilar la preparacion y el bloque por separado (el ruido por
    # compuerta, que depende de cuantas compuertas elementales hay en cada uno)
    # los pide de aca.

    def preparation_circuit(self) -> QuantumCircuit:
        """H^⊗n, la superposicion uniforme de la que arranca todo."""
        qbits_in = QuantumRegister(self.n)
        circuit = QuantumCircuit(qbits_in)
        circuit.h(qbits_in)
        return circuit

    def iteration_circuit(self) -> QuantumCircuit:
        """Un bloque de Grover, G = D·O, sin ruido."""
        qbits_in = QuantumRegister(self.n)
        circuit = QuantumCircuit(qbits_in)
        self.oracle(circuit, qbits_in, self.solutions)
        self.diffusion(circuit, qbits_in)
        return circuit
