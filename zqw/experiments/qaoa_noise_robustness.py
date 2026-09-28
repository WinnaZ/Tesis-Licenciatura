import inspect

import numpy as np

from algorithms.Classical.MaxCut import best_partitions, ring_edges
from algorithms.Quantum.QAOA import QAOA, optimal_angles
from experiments.experiment import Experiment
from models.run_history import MultiRunHistory

from utils.printers import ProgressPrinter, printer_for, robustness_summary, sweep_metric


class QaoaNoiseRobustness(Experiment):
    name = 'qaoa_noise_robustness'
    """
    El mismo barrido que iteration_noise_robustness pero sobre QAOA.

    Por cada δ se corre QAOA entero con ese ruido y se guarda la trayectoria,
    de modo que despues se pueda leer cuando el ruido rompe la flecha de
    mayorizacion y cuanto cae la probabilidad de encontrar un corte optimo.

    Hay tres diferencias con el barrido de Grover, todas heredadas de que QAOA
    es variacional.

    Los angulos se optimizan una sola vez, sin ruido, y despues quedan fijos.
    La pregunta es cuanto degrada el ruido a un algoritmo dado, no como se
    mueve el optimo al agregar ruido, que seria otro experimento.

    No hay un unico estado correcto. Los optimos de MaxCut son degenerados,
    como minimo por la simetria de dar vuelta los dos grupos, asi que pmax es
    la probabilidad de caer en cualquiera de ellos.

    La flecha puede estar rota ya sin ruido. A partir de p=3 QAOA la viola en
    capas intermedias con δ=0, asi que δ_maj puede dar 0 y eso no es un error
    del barrido sino el dato. Por eso lo que importa guardar es m_values, la
    superficie entera de M(k) contra δ, y no solo el escalar.
    """

    def __init__(self, n: int, noise: type, layers: int = 2,
                 delta_max: float = 0.004, delta_step: float = 1e-4,
                 lighten: bool = True, delta_min: float = 0.0,
                 edges: list[tuple[int, int]] | None = None,
                 p_min: float | None = None, restarts: int = 8,
                 gammas: list[float] | None = None, betas: list[float] | None = None):
        # lighten=False retiene la rho entera de cada paso, que son 4^n
        # complejos por paso y por delta. Ver la tabla de tamanos antes de usarlo.
        self.lighten = lighten
        self.n = n
        self.layers = layers
        self._noise_cls   = noise
        self._noise_param = list(inspect.signature(self._noise_cls.__init__).parameters.keys())[1]
        self.noise_type   = self._noise_cls.__name__
        # La grilla se arma siempre desde cero y recien despues se corta en
        # delta_min, por la misma razon que en los otros barridos: arrancarla
        # en delta_min daria flotantes distintos y el tramo no pegaria con uno
        # ya guardado.
        grilla = np.arange(0, delta_max + delta_step / 2, delta_step)
        self.delta_values = [d for d in grilla if d >= delta_min]
        self.edges = edges if edges is not None else ring_edges(n)
        # p_min queda en None salvo que se pida: el criterio de ventaja de
        # Gawron es de busqueda no estructurada y no tiene analogo en
        # optimizacion, asi que delta_adv no se calcula a menos que el que
        # corre el barrido diga contra que umbral quiere compararlo.
        self.p_min = p_min
        self.restarts = restarts
        # Los angulos llegan ya optimizados cuando quien llama quiere fijar la
        # realizacion, que es lo que hace el ensemble para barrer varias.
        if gammas is not None and betas is not None:
            self.gammas, self.betas = list(gammas), list(betas)
        else:
            self.gammas, self.betas = optimal_angles(n, self.edges, layers,
                                                     restarts=restarts)
        self.sol_indices = best_partitions(n, self.edges)

    def _qaoa(self, delta: float) -> QAOA:
        """El QAOA de este barrido con ruido delta."""
        noise = self._noise_cls(**{self._noise_param: delta})
        return QAOA(n=self.n, layers=self.layers, edges=self.edges,
                    gammas=self.gammas, betas=self.betas, noise=noise)

    def run(self, verbosity: int = 1) -> MultiRunHistory:
        result = MultiRunHistory(self.p_min, lighten=self.lighten)
        result.marked_indices = self.sol_indices
        result.rate_label = 'per-layer'
        out = printer_for(verbosity, ProgressPrinter, total=len(self.delta_values),
                          metric=sweep_metric(result))

        for i, delta in enumerate(self.delta_values):
            circuit, history = self._qaoa(delta).qaoa_algorithm()
            # el barrido solo lee final_state, asi que el estado post costo se
            # tira aca y no en QAOA, donde lo necesitan las animaciones
            history.drop_substeps()
            result.add(history)
            out.step(i + 1, delta, result.runs[-1])

        out.summary(*robustness_summary(result, decimals=4))
        # el circuito del ultimo delta, que es el que imprimiria run qaoa con ese ruido
        out.circuit(circuit)
        return result
