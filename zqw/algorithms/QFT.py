import math

from qiskit import QuantumCircuit, QuantumRegister
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime import SamplerV2
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

from models import RunHistory
from models.quantum_state import QuantumState
from utils.printers import bar, print_histograma, print_circuit
from shell_aesthetics import Colors, cprint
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


class QFT:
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

    def __init__(self, n: int, m: int = 0, steps: int | None = None, noise: Noise = IdentityNoise()):
        self.n = n
        # Tomamos módulo para que cualquier x fuera de rango quede bien definido
        self.x = int(m) % (2 ** n)
        self.steps = steps if steps is not None else n
        self.noise = noise

        # Simulador local AerSimulator — misma interfaz SamplerV2, no requiere cuenta
        self.backend = AerSimulator()

    def run(self, verbosity: int = 1) -> RunHistory:
        circuit, history = self.qft_algorithm(verbosity=verbosity)
        print_circuit(circuit)
        return history

    def qft_algorithm(self, verbosity: int = 0) -> tuple[QuantumCircuit, RunHistory]:
        n, steps = self.n, self.steps

        # steps pasos de qubit + 1 paso final (solo cuando el circuito es completo)
        n_history_steps = steps + (1 if steps >= n else 0)
        run_history = RunHistory(n, n_history_steps)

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
            cprint([(Colors.TEAL, f"n={n}  steps={steps}  input: {x_label}\n")])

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

            if verbosity >= 1:
                max_prob = float(after_step.probabilities.max())
                max_idx = int(after_step.probabilities.argmax())
                max_label = f"|{format(max_idx, f'0{n}b')}⟩"
                cprint([
                    (Colors.VIOLET, f"  qubit {step_idx} │ "),
                    (Colors.RST,    f"max: P({max_label}) = {max_prob:.4f}  "),
                    (Colors.VIOLET, bar(max_prob)),
                ])
            if verbosity >= 2:
                print_histograma(after_step, [])

        # ── SWAPs de inversión de bits ────────────────────────────────────────
        # El circuito produce los qubits en orden invertido respecto a la
        # definición estándar de la QFT. Los SWAPs corrigen eso: el qubit más
        # significativo del resultado queda en qbits[n-1] como se espera.
        # Solo se aplican cuando el circuito es completo (steps >= n).
        # (En muchos algoritmos — como la estimación de fase — se omiten estos
        # SWAPs porque la inversión se puede absorber en el circuito siguiente.)
        if steps >= n:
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

    def with_steps(self, steps: int) -> 'QFT':
        return QFT(self.n, m=self.x, steps=steps, noise=self.noise)

    def run_experimental(self, shots: int = 1024):
        # Ejecutar el circuito QFT con mediciones reales (sampling).
        # En lugar del vector de estado exacto, simulamos lo que ocurriría en
        # hardware real: el resultado es una distribución de mediciones con ruido de shot.
        circuit, _ = self.qft_algorithm()
        circuit.measure_all()

        pm = generate_preset_pass_manager(backend=self.backend, optimization_level=1)
        isa_circuit = pm.run(circuit)

        sampler = SamplerV2(mode=self.backend)
        result = sampler.run([isa_circuit], shots=shots).result()
        return result
