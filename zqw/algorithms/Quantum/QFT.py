import math

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister

from algorithms.Algorithm import Algorithm
from models import RunHistory
from models.state import QuantumState
from utils.printers import Printer, StepPrinter, printer_for
from shell_aesthetics import Colors
from noise.Noise import Noise
from noise.IdentityNoise import IdentityNoise

# La Transformada Cuántica de Fourier (QFT) es el análogo cuántico de la
# Transformada Discreta de Fourier (DFT). Transforma estados de la base
# computacional a la base de Fourier:
#
#   QFT|x⟩ = (1/√N) Σ_{y=0}^{N-1} e^{2πixy/N} |y⟩   donde N = 2^n
#
# La DFT clásica sobre N puntos requiere O(N log N) operaciones.
# La QFT lo hace con solo O(n²) compuertas cuánticas, una ventaja exponencial.
#
# La estructura del circuito es recursiva:
# para procesar el qubit más significativo, primero se le aplica Hadamard,
# luego compuertas de fase controlada desde los qubits restantes,
# y se repite el proceso para el siguiente qubit más significativo.
#
# Referencia: https://quantum.cloud.ibm.com/learning/en/modules/computer-science/qft


class QFT(Algorithm):
    name = 'qft'
    """
    Implementación de la Transformada Cuántica de Fourier (QFT).

    Recibe un estado de la base computacional |x⟩ y lo transforma al dominio
    de Fourier. El circuito usa O(n²) compuertas: n Hadamard, n(n-1)/2 compuertas
    de fase controlada (CP), y ⌊n/2⌋ SWAPs para revertir el orden de bits.

    n:     número de qubits
    m:     índice del estado de entrada x ∈ [0, 2^n − 1]
    steps: cuántos pasos del núcleo QFT aplicar (None = todos los n pasos)
           útil para ver la transformada a medias, o para QFTShots
    """

    def __init__(self, n: int, m: int = 0, steps: int | None = None, noise: Noise = IdentityNoise(), backend=None,
                 initial_state: np.ndarray | None = None):
        super().__init__(noise=noise, backend=backend)
        self.n = n
        # Tomamos módulo para que cualquier x fuera de rango quede bien definido
        self.x = int(m) % (2 ** n)
        self.steps = steps if steps is not None else n
        # Con initial_state la entrada deja de ser |x⟩ y pasa a ser el vector
        # que se pase. Lo pide la estimacion de fase, donde la QFT se aplica
        # sobre un estado que codifica una fase y entonces concentra en vez de
        # desparramar. Ver phase_state() mas abajo.
        self.initial_state = None if initial_state is None else np.asarray(initial_state, dtype=complex)

    def run(self, verbosity: int = 1) -> RunHistory:
        out = printer_for(verbosity, StepPrinter,
                          rows={'qubit {k}': Colors.VIOLET}, metric=self._max_prob)
        circuit, history = self.qft_algorithm(out)
        out.circuit(circuit)
        return history

    def qft_algorithm(self, out: Printer = Printer()) -> tuple[QuantumCircuit, RunHistory]:
        n, steps = self.n, self.steps

        # steps pasos de qubit + 1 paso final (solo cuando el circuito es completo)
        n_history_steps = steps + (1 if steps >= n else 0)
        run_history = self._record_history(n, n_history_steps)

        qbits = QuantumRegister(n)
        circuit = QuantumCircuit(qbits)

        # Preparar el estado de entrada. Por defecto |x⟩, aplicando X en los
        # qubits cuyo bit correspondiente en x es 1 (convención little-endian
        # de Qiskit). Con initial_state se carga el vector tal cual.
        if self.initial_state is not None:
            circuit.initialize(self.initial_state, qbits)
        else:
            for k in range(n):
                if (self.x >> k) & 1:
                    circuit.x(qbits[k])

        initial = QuantumState.from_circuit(circuit, n, label="|ψ⟩" if self.initial_state is not None else "|x⟩")
        run_history.register_initial(initial)

        x_label = "|ψ⟩" if self.initial_state is not None else f"|{format(self.x, f'0{n}b')}⟩"
        out.header(f'n={n}', f'steps={steps}', f'input: {x_label}')

        # ── Núcleo de la QFT ──────────────────────────────────────────────────
        # Procesamos los qubits de más significativo (n-1) a menos significativo (0).
        # Para cada qubit i:
        #   1. Hadamard: lleva |0⟩ → |+⟩ y |1⟩ → |−⟩, creando superposición local.
        #   2. Compuertas CP(θ): agregan la fase relativa e^{iθ} cuando el qubit
        #      de control es |1⟩. El ángulo θ = π/2^k encaja exactamente con el
        #      factor de fase e^{2πi/2^k} que exige la definición de la QFT.
        #      Cuanto más lejano es el qubit de control, más pequeño el ángulo
        #      (las contribuciones de bits menos significativos son más finas).
        for step_idx, i in enumerate(range(n - 1, -1, -1)):
            if step_idx >= steps:
                break

            circuit.h(qbits[i])
            for j in range(i - 1, -1, -1):
                # La distancia entre qubits determina la resolución de la fase:
                # distancia d = i - j → ángulo π/2^d
                angle = math.pi / 2 ** (i - j)
                circuit.cp(angle, qbits[j], qbits[i])


            # Apply our custom Noise!!
            self.noise.apply(circuit, qbits)
            after_step = QuantumState.from_circuit(circuit, n, label=f"qubit {step_idx}")
            run_history.register_step(after_step)
            out.step(step_idx, after_step)

        # ── SWAPs de inversión de bits ────────────────────────────────────────
        # El circuito produce los qubits en orden invertido respecto a la
        # definición estándar de la QFT. Los SWAPs corrigen eso: el qubit más
        # significativo del resultado queda en qbits[n-1] como se espera.
        # Solo se aplican cuando el circuito es completo (steps >= n).
        # (En muchos algoritmos, como la estimación de fase, se omiten estos
        # SWAPs porque la inversión se puede absorber en el circuito siguiente.)
        if steps >= n:
            for i in range(n // 2):
                circuit.swap(qbits[i], qbits[n - 1 - i])

            final = QuantumState.from_circuit(circuit, n, label="final")
            run_history.register_step(final)

            out.row('final', f'QFT{x_label} computada, amplitudes uniformes con fases')
            out.histogram(final)

        return circuit, run_history

    def _max_prob(self, state) -> tuple[str, float]:
        """Lo que el printer muestra de cada estado, el elemento de la base mas probable."""
        p = float(state.probabilities.max())
        top = int(state.probabilities.argmax())
        return f"max: P(|{format(top, f'0{self.n}b')}⟩) = {p:.4f}", p

    def with_steps(self, steps: int) -> 'QFT':
        return QFT(self.n, m=self.x, steps=steps, noise=self.noise)

    def _build_circuit(self) -> QuantumCircuit:
        circuit, _ = self.qft_algorithm()
        return circuit


def phase_state(n: int, phi: float) -> np.ndarray:
    """(1/√N) Σ_k e^{2πiφk} |k⟩, la entrada de la estimacion de fase.

    Es el estado que dejan las U controladas de la estimacion de fase, justo
    antes de la transformada. Como no depende de cual sea U sino solo de φ, se
    lo puede preparar directo y eso deja el experimento concentrado en la parte
    que mayoriza.

    La diferencia con |x⟩ es toda. Sobre un estado de la base la QFT devuelve
    amplitudes de modulo constante, o sea desparrama. Sobre este concentra la
    probabilidad en un unico elemento, que es la direccion en la que Grover
    tambien se mueve, y por eso aca la flecha de mayorizacion creciente tiene
    algo que decir.

    Referencia: Orus, Latorre y Martin-Delgado, arXiv:quant-ph/0206134
    """
    N = 2 ** n
    return np.array([np.exp(2j * np.pi * phi * k) for k in range(N)]) / np.sqrt(N)
