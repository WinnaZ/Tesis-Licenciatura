import numpy as np

from algorithms.Algorithm import Algorithm
from models import RunHistory
from models.state import MixedQuantumState
from shell_aesthetics import Colors, cprint

# MaxCut es un problema, no un algoritmo cuantico, y por eso vive del lado
# clasico. Dado un grafo hay que partir sus nodos en dos grupos de manera que
# queden cortadas la mayor cantidad de aristas posible.
#
# Una particion se escribe como un entero: el bit k dice de que lado cae el
# nodo k, con la convencion little-endian que usa qiskit para ordenar los
# qubits. Asi la misma representacion sirve para una solucion clasica y para un
# estado de la base computacional, que es lo que permite comparar los dos
# mundos sin traducir nada.
#
# Este modulo tiene entonces dos cosas. La definicion del problema, que QAOA
# importa para saber que esta optimizando, y un solver clasico goloso que sirve
# de referencia contra la cual medir al cuantico.
#
# El problema es NP-dificil en general, asi que el optimo se busca por fuerza
# bruta y eso solo es viable para los tamaños chicos con los que trabajamos.


def ring_edges(n: int) -> list[tuple[int, int]]:
    """El grafo por defecto, un anillo de n nodos.

    Se elige un anillo y no un grafo al azar para que la instancia quede fija
    sin depender de una semilla, que es lo que permite comparar corridas de
    distintos tamaños entre si. Un anillo par ademas es bipartito, asi que su
    optimo corta todas las aristas y da un punto de referencia conocido.
    """
    return [(i, (i + 1) % n) for i in range(n)]


def cut_value(partition: int, edges: list[tuple[int, int]]) -> int:
    """Cuantas aristas corta una particion.

    Una arista cuenta cuando sus dos extremos caen de lados distintos, o sea
    cuando los bits correspondientes difieren.
    """
    return sum(1 for u, v in edges if ((partition >> u) & 1) != ((partition >> v) & 1))


def max_cut_value(n: int, edges: list[tuple[int, int]]) -> int:
    """El corte optimo, por fuerza bruta sobre las 2^n particiones."""
    return max(cut_value(p, edges) for p in range(2 ** n))


def best_partitions(n: int, edges: list[tuple[int, int]]) -> list[int]:
    """Todas las particiones que alcanzan el optimo.

    Siempre hay mas de una: dar vuelta los dos grupos deja el mismo corte, asi
    que las soluciones vienen de a pares como minimo.
    """
    optimo = max_cut_value(n, edges)
    return [p for p in range(2 ** n) if cut_value(p, edges) == optimo]


def expected_cut(probabilities: np.ndarray, edges: list[tuple[int, int]]) -> float:
    """El corte promedio que da una distribucion sobre particiones."""
    cortes = np.array([cut_value(p, edges) for p in range(len(probabilities))])
    return float(probabilities @ cortes)


def approximation_ratio(probabilities: np.ndarray, edges: list[tuple[int, int]],
                        n: int) -> float:
    """Corte esperado sobre corte optimo, entre 0 y 1.

    Es la figura de merito de MaxCut y la que ocupa, para QAOA, el lugar que en
    Grover ocupa la probabilidad del estado marcado. La diferencia es que aca no
    hay un unico estado correcto, porque los optimos son degenerados.
    """
    return expected_cut(probabilities, edges) / max_cut_value(n, edges)


def greedy_partition(n: int, edges: list[tuple[int, int]]) -> list[int]:
    """Resuelve MaxCut de forma golosa y devuelve el lado de cada nodo.

    Recorre los nodos en orden y pone a cada uno del lado que mas aristas corta
    contra los que ya estan ubicados. El primero se fija de un lado porque la
    solucion es simetrica y elegir por el desempata sin perder nada.

    No garantiza el optimo. Es justamente el punto: da la cota clasica barata
    contra la cual tiene sentido medir lo que logra el cuantico.
    """
    lados = [0] * n
    for nodo in range(1, n):
        vecinos = [(u, v) for u, v in edges if nodo in (u, v)]
        corta_si_cero = sum(1 for u, v in vecinos
                            for otro in (u + v - nodo,)
                            if otro < nodo and lados[otro] != 0)
        corta_si_uno = sum(1 for u, v in vecinos
                           for otro in (u + v - nodo,)
                           if otro < nodo and lados[otro] != 1)
        lados[nodo] = 0 if corta_si_cero >= corta_si_uno else 1
    return lados


class MaxCut(Algorithm):
    name = 'maxcut'
    """
    MaxCut resuelto de forma golosa, como referencia clasica de QAOA.

    Hereda de Algorithm para que el shell lo descubra y lo corra igual que a
    los cuanticos. El unico precio es que la base construye un simulador de Aer
    que este algoritmo no usa, y que el ruido queda en IdentityNoise porque un
    algoritmo clasico no tiene donde meterlo.

    La trayectoria que devuelve son las decisiones del goloso. Despues de
    ubicar k nodos, el estado es la distribucion uniforme sobre todas las
    particiones que todavia son compatibles con esas decisiones. Arranca en la
    uniforme sobre las 2^n, igual que QAOA, y termina concentrada en la
    particion que el goloso encontro.

    n:     cantidad de nodos del grafo
    edges: las aristas, por defecto un anillo
    """

    def __init__(self, n: int, edges: list[tuple[int, int]] | None = None, **kwargs):
        super().__init__(**kwargs)
        self.n = n
        self.edges = edges if edges is not None else ring_edges(n)
        # Un paso por cada nodo que el goloso ubica, salvo el primero, que se
        # fija por simetria y no es una decision.
        self.steps = n - 1

    def _consistentes(self, lados: list[int], decididos: int) -> np.ndarray:
        """Uniforme sobre las particiones compatibles con los primeros `decididos` nodos."""
        probabilidades = np.zeros(2 ** self.n)
        for p in range(2 ** self.n):
            if all(((p >> k) & 1) == lados[k] for k in range(decididos)):
                probabilidades[p] = 1.0
        return probabilidades / probabilidades.sum()

    def run(self, verbosity: int = 1) -> RunHistory:
        historia = self._record_history(self.n, self.steps)
        lados = greedy_partition(self.n, self.edges)
        optimo = max_cut_value(self.n, self.edges)

        estado = MixedQuantumState(None, 'initial',
                                   _probs=self._consistentes(lados, 0))
        historia.register_initial(estado)

        if verbosity >= 1:
            cprint([(Colors.TEAL, f'n={self.n}  aristas={len(self.edges)}  '
                                  f'corte optimo={optimo}\n')])

        for k in range(1, self.n):
            estado = MixedQuantumState(None, f'step {k}',
                                       _probs=self._consistentes(lados, k + 1))
            historia.register_step(estado)
            if verbosity >= 1:
                r = expected_cut(estado.probabilities, self.edges) / optimo
                cprint([(Colors.TEAL, f'── Nodo {k}/{self.steps} {"─" * 28}\n'),
                        (Colors.FUCHSIA, '  cociente de aproximacion │'),
                        (Colors.RST, f' {r:.4f}\n')])

        if verbosity >= 1:
            encontrado = cut_value(self.solution, self.edges)
            cprint([(Colors.VIOLET, f'\n  goloso: corte {encontrado} de {optimo}, '
                                    f'cociente {encontrado / optimo:.4f}\n')])
        return historia

    @property
    def solution(self) -> int:
        """La particion que encuentra el goloso, como indice de la base."""
        lados = greedy_partition(self.n, self.edges)
        return sum(b << k for k, b in enumerate(lados))

    @property
    def best_indices(self) -> list[int]:
        """Las particiones optimas, las que el cuantico deberia encontrar."""
        return best_partitions(self.n, self.edges)
