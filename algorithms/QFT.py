import math

from qiskit import QuantumCircuit, QuantumRegister

from models import RunHistory
from models.quantum_state import QuantumState
from utils.printers import bar, print_histograma
from shell_aesthetics import Colors, cprint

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


class QFT:
    """
    Implementación de la Transformada Cuántica de Fourier (QFT).

    Recibe un estado de la base computacional |x⟩ y lo transforma al dominio
    de Fourier. El circuito usa O(n²) compuertas: n Hadamard, n(n-1)/2 compuertas
    de fase controlada (CP), y ⌊n/2⌋ SWAPs para revertir el orden de bits.

    n: número de qubits
    m: índice del estado de entrada x ∈ [0, 2^n − 1] — el shell lo pasa como
       segundo argumento posicional (igual que m en Grover)
    """

    def __init__(self, n: int, m: int = 0):
        self.n = n
        # Tomamos módulo para que cualquier x fuera de rango quede bien definido
        self.x = int(m) % (2 ** n)

    def run(self, verbosity: int = 1) -> RunHistory:
        _, history = self.qft_algorithm(verbosity=verbosity)
        return history

    def qft_algorithm(self, verbosity: int = 0) -> tuple[QuantumCircuit, RunHistory]:
        n = self.n

        # n pasos (uno por qubit procesado) + 1 paso final tras los SWAPs
        run_history = RunHistory(n, n + 1)

        qbits = QuantumRegister(n)
        circuit = QuantumCircuit(qbits)

        # Preparar el estado de entrada |x⟩ aplicando X en los qubits
        # cuyo bit correspondiente en x es 1 (convención little-endian de Qiskit)
        for k in range(n):
            if (self.x >> k) & 1:
                circuit.x(qbits[k])

        initial = QuantumState.from_circuit(circuit, n, label="|x⟩")
        run_history.register_initial(initial)

        x_label = f"|{format(self.x, f'0{n}b')}⟩"
        if verbosity >= 1:
            cprint([(Colors.TEAL, f"n={n}  input: {x_label}\n")])

        # ── Núcleo de la QFT ──────────────────────────────────────────────────
        # Procesamos los qubits de más significativo (n-1) a menos significativo (0).
        # Para cada qubit i:
        #   1. Hadamard: lleva |0⟩ → |+⟩ y |1⟩ → |−⟩, creando superposición local.
        #   2. Compuertas CP(θ): agregan la fase relativa e^{iθ} cuando el qubit
        #      de control es |1⟩. El ángulo θ = π/2^k encaja exactamente con el
        #      factor de fase e^{2πi/2^k} que exige la definición de la QFT.
        #      Cuanto más lejano es el qubit de control, más pequeño el ángulo
        #      (las contribuciones de bits menos significativos son más finas).
        for i in range(n - 1, -1, -1):
            circuit.h(qbits[i])

            for j in range(i - 1, -1, -1):
                # La distancia entre qubits determina la resolución de la fase:
                # k = i - j pasos de distancia → ángulo π/2^k
                angle = math.pi / 2 ** (i - j)
                circuit.cp(angle, qbits[j], qbits[i])

            step_num = n - 1 - i
            after_step = QuantumState.from_circuit(circuit, n, label=f"qubit {step_num}")
            run_history.register_step(after_step)

            if verbosity >= 1:
                max_prob = float(after_step.probabilities.max())
                max_idx = int(after_step.probabilities.argmax())
                max_label = f"|{format(max_idx, f'0{n}b')}⟩"
                cprint([
                    (Colors.VIOLET, f"  qubit {step_num} │ "),
                    (Colors.RST,    f"max: P({max_label}) = {max_prob:.4f}  "),
                    (Colors.VIOLET, bar(max_prob)),
                ])
            if verbosity >= 2:
                print_histograma(after_step, [])

        # ── SWAPs de inversión de bits ────────────────────────────────────────
        # El circuito produce los qubits en orden invertido respecto a la
        # definición estándar de la QFT. Los SWAPs corrigen eso: el qubit más
        # significativo del resultado queda en qbits[n-1] como se espera.
        # (En muchos algoritmos — como la estimación de fase — se omiten estos
        # SWAPs porque la inversión se puede absorber en el circuito siguiente.)
        for i in range(n // 2):
            circuit.swap(qbits[i], qbits[n - 1 - i])

        final = QuantumState.from_circuit(circuit, n, label="final")
        run_history.register_step(final)

        if verbosity >= 1:
            cprint([
                (Colors.FUCHSIA, "  final   │ "),
                (Colors.RST,     f"QFT{x_label} computada — amplitudes uniformes con fases\n"),
            ])
        if verbosity >= 2:
            print_histograma(final, [])

        return circuit, run_history
