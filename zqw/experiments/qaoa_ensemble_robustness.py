import numpy as np

from algorithms.Classical.MaxCut import ring_edges
from algorithms.Quantum.QAOA import optimal_angles
from experiments.experiment import Experiment
from experiments.qaoa_noise_robustness import QaoaNoiseRobustness
from models.run_history import MultiRunHistory
from utils.printers import ProgressPrinter, printer_for


class QaoaEnsembleRobustness(Experiment):
    name = 'qaoa_ensemble_robustness'
    """
    El barrido de ruido de QAOA repetido sobre varios optimos distintos.

    Hace falta porque en QAOA δ_maj no es una propiedad del par (n, canal). La
    optimizacion clasica cae en optimos degenerados, y dos juegos de angulos
    que alcanzan el mismo cociente de aproximacion pueden tener trayectorias
    distintas: en un anillo de cuatro nodos con p=3, cinco de ocho optimos
    violan la mayorizacion sin ruido y tres no, llegando todos al corte exacto.
    Preguntar cuanto vale δ_maj tiene entonces una distribucion por respuesta.

    Devuelve un MultiRunHistory comun, con R corridas por cada δ en vez de una.
    Quedan ordenadas con δ afuera y realizacion adentro, de modo que δ_maj
    sigue queriendo decir algo, el primer δ donde alguna realizacion rompe, o
    sea la del optimo mas fragil. El grafico de robustez, en vez de una linea,
    dibuja R puntos por δ, que es la dispersion que interesa ver.

    Las R optimizaciones se hacen una sola vez y despues cada juego de angulos
    barre la grilla entera, asi que no se multiplican por la cantidad de δ.

    realizations: cuantos optimos distintos muestrear
    seed:         semilla madre, de ahi sale la de cada realizacion
    """

    def __init__(self, n: int, noise: type, layers: int = 2,
                 realizations: int = 20, seed: int | None = None,
                 delta_max: float = 0.25, delta_step: float = 0.005,
                 lighten: bool = True, delta_min: float = 0.0,
                 edges: list[tuple[int, int]] | None = None,
                 p_min: float | None = None, restarts: int = 5):
        self.n = n
        self.layers = layers
        self.realizations = int(realizations)
        self.seed = seed
        self.restarts = restarts
        self.edges = edges if edges is not None else ring_edges(n)
        self.noise_type = noise.__name__
        self._barrido = dict(n=n, noise=noise, layers=layers, delta_max=delta_max,
                             delta_step=delta_step, lighten=lighten,
                             delta_min=delta_min, edges=self.edges, p_min=p_min)

    def run(self, verbosity: int = 1) -> MultiRunHistory:
        semillas = np.random.SeedSequence(self.seed).spawn(self.realizations)
        barridos = []
        out = printer_for(verbosity, ProgressPrinter, total=self.realizations,
                          label='realizaciones')

        for r in range(self.realizations):
            gammas, betas = optimal_angles(self.n, self.edges, self.layers,
                                           restarts=self.restarts, seed=semillas[r])
            barrido = QaoaNoiseRobustness(gammas=gammas, betas=betas, **self._barrido)
            barridos.append(barrido.run(verbosity=0))
            out.step(r + 1)

        # Cada barrido recorrio la grilla entera, asi que las corridas vienen
        # agrupadas por realizacion. Se intercalan para que queden agrupadas por
        # δ, que es lo que hace que delta_maj y el grafico lean bien.
        resultado = barridos[0]
        resultado.runs = [b.runs[i] for i in range(len(barridos[0].runs)) for b in barridos]
        resultado._derived_cache = {}
        resultado.realizations = self.realizations

        out.summary(*self._resumen(resultado))
        # el circuito de la ultima realizacion en el ultimo delta, como el barrido
        # solo. Las demas realizaciones tienen el mismo circuito con otros angulos
        out.circuit(barrido._qaoa(barrido.delta_values[-1])._build_circuit())
        return resultado

    def _resumen(self, resultado: MultiRunHistory) -> list[str]:
        R = self.realizations
        deltas = resultado.delta_values[::R]
        # (cantidad de δ, realizaciones): cada fila es un δ, cada columna un optimo
        rotas = np.array(resultado.arrow_broken_values).reshape(len(deltas), R)
        pmax = np.array(resultado.pmax_values).reshape(len(deltas), R)
        tasa = rotas.mean(axis=1)

        # El δ_maj de cada realizacion por separado, que es la distribucion que
        # justifica todo este experimento.
        propios = [next((d for d, roto in zip(deltas, rotas[:, j]) if roto), None)
                   for j in range(R)]
        rompen = [x for x in propios if x is not None]
        mediana = next((d for d, t in zip(deltas, tasa) if t >= 0.5), None)

        lineas = [f'  realizaciones           {R}',
                  f'  rotas ya en δ=0         {int(rotas[0].sum())} de {R}',
                  f'  rompen en algun δ       {len(rompen)} de {R}',
                  f'  δ_maj mediana           {"nunca" if mediana is None else f"{mediana:.4f}"}']
        if rompen:
            lineas.append(f'  δ_maj min y max         {min(rompen):.4f}  {max(rompen):.4f}')
        lineas.append(f'  pmax en δ=0             {pmax[0].mean():.4f} ± {pmax[0].std(ddof=1) if R > 1 else 0:.4f}')
        return lineas
