
import numpy as np
from qiskit import QuantumCircuit, QuantumRegister

from algorithms.Algorithm import Algorithm
from models import RunHistory
from models.state import QuantumState
from algorithms.Classical.MaxCut import (approximation_ratio, best_partitions,
                                         cut_value, expected_cut, max_cut_value,
                                         ring_edges)
from utils.printers import Printer, StepPrinter, printer_for
from shell_aesthetics import Colors
from noise.Noise import Noise
from noise.IdentityNoise import IdentityNoise

# QAOA resuelve problemas de optimizacion combinatoria alternando dos
# evoluciones. Una las codifica, la otra las mezcla.
#
# El problema que usamos es MaxCut, definido en algorithms/Classical/MaxCut.py
# junto con su solver goloso. Cada qubit es un nodo y su valor dice en que
# grupo cae, asi que un estado de la base computacional es una particion y el
# algoritmo busca la que corta mas.
#
# El costo se escribe como un hamiltoniano diagonal C = Σ Z_i Z_j sobre las
# aristas. Una arista aporta menos cuando sus dos nodos caen en grupos
# distintos, asi que minimizar C es maximizar el corte.
#
# Cada capa aplica primero e^{-iγC}, que le pone a cada particion una fase
# proporcional a lo mala que es, y despues e^{-iβB} con B = Σ X_i, que mezcla
# las particiones entre si y convierte esas fases en diferencias de amplitud.
# Con p capas hay 2p angulos, y esos angulos se eligen por optimizacion
# clasica.
#
# La diferencia de fondo con Grover es que Grover sabe de antemano cuantas
# iteraciones hacen falta y todas son iguales, mientras que aca cada capa tiene
# sus propios angulos y la profundidad p es una decision de diseño.
#
# Referencia: Farhi, Goldstone y Gutmann, "A Quantum Approximate Optimization
# Algorithm", arXiv:1411.4028


def optimal_angles(n: int, edges: list[tuple[int, int]], layers: int,
                   restarts: int = 8, seed=0) -> tuple[list[float], list[float]]:
    """Los 2p angulos que maximizan el corte esperado, sin ruido.

    El paisaje tiene minimos locales, asi que se optimiza desde varios puntos
    de partida al azar y se queda el mejor. La optimizacion corre una sola vez
    por instancia y despues los angulos quedan fijos: un barrido de ruido
    pregunta cuanto degrada el ruido a un algoritmo dado, no como se mueve el
    optimo, que seria otro experimento.
    """
    from scipy.optimize import minimize

    def corte_negativo(parametros: np.ndarray) -> float:
        gammas, betas = parametros[:layers], parametros[layers:]
        algoritmo = QAOA(n, layers=layers, edges=edges,
                         gammas=list(gammas), betas=list(betas))
        _, historia = algoritmo.qaoa_algorithm()
        return -expected_cut(historia.final_state.probabilities, edges)

    rng = np.random.default_rng(seed)
    mejor = None
    for _ in range(restarts):
        inicio = rng.uniform(0, np.pi, size=2 * layers)
        r = minimize(corte_negativo, inicio, method='COBYLA',
                     options={'maxiter': 200})
        if mejor is None or r.fun < mejor.fun:
            mejor = r
    return list(mejor.x[:layers]), list(mejor.x[layers:])


class QAOA(Algorithm):
    name = 'qaoa'
    """
    Quantum Approximate Optimization Algorithm sobre MaxCut.

    Arranca de la superposicion uniforme y aplica `layers` capas, cada una
    formada por la evolucion de costo e^{-iγC} seguida de la de mezcla
    e^{-iβB}. Los angulos γ y β se pasan ya optimizados; `optimal_angles` los
    calcula.

    n:      cantidad de qubits, que es la cantidad de nodos del grafo
    layers: profundidad p, cuantas veces se repite el par costo y mezcla
    edges:  las aristas del grafo, por defecto un anillo
    gammas: los p angulos de la evolucion de costo
    betas:  los p angulos de la evolucion de mezcla
    """

    def __init__(self, n: int, layers: int = 1, edges: list[tuple[int, int]] | None = None,
                 gammas: list[float] | None = None, betas: list[float] | None = None,
                 noise: Noise = IdentityNoise(), backend=None):
        super().__init__(noise=noise, backend=backend)
        self.n = n
        self.layers = layers
        self.edges = edges if edges is not None else ring_edges(n)
        self.gammas = list(gammas) if gammas is not None else [0.0] * layers
        self.betas = list(betas) if betas is not None else [0.0] * layers
        if len(self.gammas) != layers or len(self.betas) != layers:
            raise ValueError(f'hacen falta {layers} gammas y {layers} betas, '
                             f'llegaron {len(self.gammas)} y {len(self.betas)}')
        # steps es el nombre que usan RunHistory y el repr de Algorithm para
        # decir cuantos pasos tiene la trayectoria. En QAOA un paso es una capa.
        self.steps = layers

    # Las dos mitades de una capa, cada una en su propio circuito, del mismo
    # modo que Grover separa oraculo y difusion. El barrido de ruido registra
    # el estado despues de cada una.

    def cost_layer(self, circuit: QuantumCircuit, qbits: QuantumRegister, gamma: float):
        """e^{-iγC} con C = Σ Z_i Z_j sobre las aristas.

        RZZ(θ) es exp(-iθ/2 · Z⊗Z), asi que la arista pide RZZ(2γ). Las
        rotaciones de distintas aristas conmutan entre si porque todas son
        diagonales, de modo que el orden en que se escriben no cambia nada.
        """
        for u, v in self.edges:
            circuit.rzz(2 * gamma, qbits[u], qbits[v])

    def mixer_layer(self, circuit: QuantumCircuit, qbits: QuantumRegister, beta: float):
        """e^{-iβB} con B = Σ X_i, o sea una RX(2β) sobre cada qubit.

        Es el analogo de la difusion de Grover: la parte que no mira el
        problema y se limita a redistribuir amplitud entre las particiones.
        """
        for q in qbits:
            circuit.rx(2 * beta, q)

    def run(self, verbosity: int = 1) -> RunHistory:
        out = printer_for(verbosity, StepPrinter,
                          title='Capa', total=self.steps, marked=self.best_indices,
                          rows={'cociente de aproximacion': Colors.FUCHSIA},
                          metric=self._ratio)
        circuit, history = self.qaoa_algorithm(out)
        out.circuit(circuit)
        return history

    def reseed(self, seed) -> 'QAOA':
        """Otro juego de angulos, optimizado desde otro punto de arranque.

        En RandomCircuit resembrar cambia el circuito. Aca cambia en cual de
        los optimos cae la optimizacion clasica, que es la unica aleatoriedad
        que tiene QAOA. Dos juegos de angulos pueden dar el mismo cociente de
        aproximacion y trayectorias distintas, asi que la variabilidad sobre
        los optimos es parte del fenomeno y no ruido a promediar.
        """
        gammas, betas = optimal_angles(self.n, self.edges, self.layers, seed=seed)
        return QAOA(self.n, layers=self.layers, edges=self.edges,
                    gammas=gammas, betas=betas, noise=self.noise)

    def qaoa_algorithm(self, out: Printer = Printer()):
        n = self.n
        run_history = self._record_history(n, self.steps)

        qbits = QuantumRegister(n)
        circuit = QuantumCircuit(qbits)
        circuit.h(qbits)

        # El estado se evoluciona capa por capa, igual que en Grover, en vez de
        # re-simular el circuito acumulado en cada extraccion.
        current_state = QuantumState.from_circuit(circuit, n, label='initial')
        run_history.register_initial(current_state)

        out.header(f'n={n}', f'capas={self.layers}', f'aristas={len(self.edges)}',
                   f'corte optimo={max_cut_value(n, self.edges)}')

        for i in range(self.steps):
            costo = QuantumCircuit(qbits)
            self.cost_layer(costo, qbits, self.gammas[i])
            circuit.compose(costo, inplace=True)
            current_state = current_state.evolve(costo, label=f'step {i + 1}')
            after_cost = current_state

            mezcla = QuantumCircuit(qbits)
            self.mixer_layer(mezcla, qbits, self.betas[i])
            # El ruido entra una vez por capa, sobre el bloque de mezcla, que es
            # donde Grover lo mete en la difusion.
            self.noise.apply(mezcla, qbits)
            circuit.compose(mezcla, inplace=True)
            current_state = current_state.evolve(mezcla, label=f'step {i + 1}')
            after_mixer = current_state

            run_history.register_step(after_cost, after_mixer)
            # solo se muestra el estado despues de la mezcla, que es el que cierra la capa
            out.step(i + 1, after_mixer)

        return circuit, run_history

    def _ratio(self, state) -> tuple[str, None]:
        """Lo que el printer muestra de cada capa, el cociente de aproximacion. Va sin barra."""
        return f'{approximation_ratio(state.probabilities, self.edges, self.n):.4f}', None

    def _build_circuit(self) -> QuantumCircuit:
        circuit, _ = self.qaoa_algorithm()
        return circuit

    def with_steps(self, steps: int) -> 'QAOA':
        """Las primeras `steps` capas, con los angulos que ya tiene.

        Ojo que eso no es un QAOA optimo de profundidad `steps`, porque esos
        angulos fueron optimizados para la profundidad original. Sirve para
        mirar la trayectoria, no para comparar profundidades entre si.
        """
        return QAOA(self.n, layers=steps, edges=self.edges,
                    gammas=self.gammas[:steps], betas=self.betas[:steps],
                    noise=self.noise)

    @property
    def best_indices(self) -> list[int]:
        """Las particiones que alcanzan el corte optimo.

        Ocupa el lugar de sol_indices en Grover, con la diferencia de que aca
        siempre hay mas de una: dar vuelta los dos grupos no cambia el corte.
        """
        return best_partitions(self.n, self.edges)

    # Los pedazos del circuito por separado, sin ruido y sin simular, que es lo
    # que pide el ruido por compuerta para contar cuantas compuertas
    # elementales tiene cada bloque.

    def preparation_circuit(self) -> QuantumCircuit:
        """H^⊗n, la superposicion uniforme sobre todas las particiones."""
        qbits = QuantumRegister(self.n)
        circuit = QuantumCircuit(qbits)
        circuit.h(qbits)
        return circuit

    def iteration_circuit(self, layer: int = 0) -> QuantumCircuit:
        """Una capa entera, costo y mezcla, sin ruido.

        Lleva indice de capa y Grover no, porque las iteraciones de Grover son
        todas identicas y las capas de QAOA tienen cada una sus angulos.
        """
        qbits = QuantumRegister(self.n)
        circuit = QuantumCircuit(qbits)
        self.cost_layer(circuit, qbits, self.gammas[layer])
        self.mixer_layer(circuit, qbits, self.betas[layer])
        return circuit
