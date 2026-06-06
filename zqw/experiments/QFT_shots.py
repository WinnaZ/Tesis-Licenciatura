from algorithms.QFT import QFT
from experiments.experiment import Experiment
from models import RunHistory
from models.quantum_state import QuantumState
from utils.printers import print_step, print_histograma, print_initial
from shell_aesthetics import Colors, cprint

# QFTShots es el análogo de GroverShots pero para la QFT.
#
# En GroverShots, el "paso k" aplica k iteraciones del operador de Grover,
# y vemos cómo la probabilidad del estado marcado SUBE de ~1/N a ~1.
#
# En QFTShots, el "paso k" aplica k pasos del núcleo de la QFT (de n posibles),
# y vemos cómo la probabilidad del estado de entrada BAJA de 1 a ~1/N.
# Es la imagen espejo de Grover: concentración → uniformidad.
#
# Para cada k, se ejecuta QFT(n, x, steps=k).run_experimental(shots=s)
# para simular el ruido de shot que tendría un experimento real.


class QFTShots(Experiment):
    name = 'qft_shots'
    """
    Construye un historial de probabilidades QFT ejecutando el circuito
    experimentalmente con s shots para cada paso parcial k = 1…n.

    Para cada k, aplica solo los primeros k pasos del núcleo QFT y mide.
    Muestra cómo la distribución pasa de concentrada (cerca de |x⟩) a
    uniforme (1/N en todos los estados) a medida que se agrega más del circuito.

    n: número de qubits
    s: shots por paso (ruido de shot más bajo cuanto mayor sea s)
    m: índice del estado de entrada x (igual que en QFT)
    """

    def __init__(self, n: int, s: int = 1024, m: int = 0):
        self.n = n
        self.s = s
        self.x = int(m) % (2 ** n)

    def run(self, verbosity: int = 1) -> RunHistory:
        n, s = self.n, self.s
        x_label = f"|{format(self.x, f'0{n}b')}⟩"

        # El estado inicial ideal es |x⟩ — probabilidad 1 en el estado de entrada
        import numpy as np
        initial_probs = np.zeros(2 ** n)
        initial_probs[self.x] = 1.0
        initial = QuantumState(np.sqrt(initial_probs), label="initial")

        run_history = RunHistory(n, n)
        run_history.register_initial(initial)

        if verbosity >= 1:
            cprint([(Colors.TEAL, f"n={n}  input: {x_label}  shots/step: {s}\n")])
        if verbosity >= 2:
            print_initial(initial, [self.x])

        for k in range(1, n + 1):
            # Ejecutar QFT con solo k pasos del núcleo (circuito parcial)
            result = QFT(n, m=self.x, steps=k).run_experimental(shots=s)
            state = QuantumState.from_primitive_result(result, n_qubits=n, label=f"step {k}")

            # La probabilidad máxima baja de ~0.5 (k=1) a ~1/N (k=n)
            # — análogo inverso a la probabilidad del estado marcado en GroverShots
            max_prob = float(state.probabilities.max())

            if verbosity >= 1:
                print_step(k, n, x_label, max_prob)
            if verbosity >= 2:
                print_histograma(state, [self.x])

            run_history.register_step(state)

        return run_history
