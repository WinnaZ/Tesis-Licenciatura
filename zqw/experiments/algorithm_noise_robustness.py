import inspect

import numpy as np

from experiments.experiment import Experiment
from models.run_history import MultiRunHistory
from utils.printers import ProgressPrinter, printer_for, robustness_summary, sweep_metric


class AlgorithmNoiseRobustness(Experiment):
    name = 'algorithm_noise_robustness'
    """
    El mismo barrido de ruido que iteration_noise_robustness, pero sobre
    cualquier algoritmo en vez de solo Grover.

    Para cada δ construye el algoritmo con ese ruido, lo corre entero y guarda
    la trayectoria. De ahi salen M(k) en cada paso y la probabilidad del
    resultado correcto, que es lo mismo que el barrido de Grover produce.

    Funciona para cualquier Algorithm porque la ABC ya garantiza lo unico que
    hace falta: que el ruido entre por el constructor y que run() devuelva un
    RunHistory. No hay nada especifico de ningun algoritmo aca.

    algo:    la clase del algoritmo, por ejemplo QFT o Grover
    params:  lo que esa clase necesita, por ejemplo n=6 o initial_state=...
    marked:  los indices cuya probabilidad suma pmax, si el algoritmo no los
             expone por su cuenta

    Dos cosas que el barrido no decide y conviene saber al leer el resultado.
    La flecha se mide en el sentido creciente, el de Grover, o sea si cada paso
    concentra mas que el anterior. Un algoritmo que desparrama, como la QFT
    sobre un estado de la base, da M negativo en todos los pasos sin que el
    ruido tenga nada que ver. Y p_min queda en None salvo que se pase, porque
    el criterio de ventaja de Gawron es de busqueda no estructurada.
    """

    def __init__(self, algo: type, noise: type, delta_max: float = 0.004,
                 delta_step: float = 1e-4, lighten: bool = True,
                 delta_min: float = 0.0, p_min: float | None = None,
                 marked: list[int] | None = None, rate_label: str = 'per-step',
                 **params):
        self.algo = algo
        self.params = params
        self.lighten = lighten
        self.p_min = p_min
        self.rate_label = rate_label
        self._noise_cls   = noise
        self._noise_param = list(inspect.signature(self._noise_cls.__init__).parameters.keys())[1]
        self.noise_type   = self._noise_cls.__name__
        # La grilla se arma desde cero y recien despues se corta en delta_min,
        # porque arange calcula inicio + i*paso y arrancarla en delta_min daria
        # flotantes distintos de los de la corrida entera.
        grilla = np.arange(0, delta_max + delta_step / 2, delta_step)
        self.delta_values = [d for d in grilla if d >= delta_min]
        self.marked = marked if marked is not None else self._marcados()

    def _marcados(self) -> list[int] | None:
        """Lo que el algoritmo diga que es correcto, si lo dice.

        Grover expone sol_indices y QAOA best_indices. El que no exponga
        ninguno deja marked en None, y entonces pmax pasa a ser la
        probabilidad del elemento mas probable sin saber cual es el correcto.
        """
        sin_ruido = self._noise_cls(**{self._noise_param: 0.0})
        muestra = self.algo(noise=sin_ruido, **self.params)
        for atributo in ('sol_indices', 'best_indices'):
            valor = getattr(muestra, atributo, None)
            if valor:
                return list(valor)
        return None

    def run(self, verbosity: int = 1) -> MultiRunHistory:
        result = MultiRunHistory(self.p_min, lighten=self.lighten)
        result.marked_indices = self.marked
        result.rate_label = self.rate_label
        out = printer_for(verbosity, ProgressPrinter, total=len(self.delta_values),
                          metric=sweep_metric(result))

        for i, delta in enumerate(self.delta_values):
            noise = self._noise_cls(**{self._noise_param: delta})
            history = self.algo(noise=noise, **self.params).run(verbosity=0)
            # el barrido solo lee final_state, asi que los substeps que algunos
            # algoritmos registran para las animaciones se tiran aca
            history.drop_substeps()
            result.add(history)
            out.step(i + 1, delta, result.runs[-1])

        out.summary(*robustness_summary(result, decimals=5))
        return result
