import numpy as np

from experiments.experiment import Experiment
from models.majorization_stats import MajorizationStats
from utils.majorization import lorenz_curve
from utils.printers import print_progress_bar

# Promedia las curvas de Lorenz sobre muchas realizaciones de un circuito
# aleatorio, como en Vallejos, de Melo y Carlo (Phys. Rev. A 104, 012602).
#
# Una sola realizacion es muy ruidosa: de un paso al siguiente las curvas de
# Lorenz se cruzan seguido (ninguna mayoriza a la otra). Si promediamos muchas
# realizaciones los cruces desaparecen y queda una mayorizacion decreciente
# prolija (Fig. 1 del paper). La desviacion estandar de las curvas es lo que
# separa a los gate sets universales de los que no lo son (Fig. 3).
#
# Igual que shots, no depende de un algoritmo en particular: sirve para
# cualquiera que tenga reseed(). Por ahora el unico es RandomCircuit.


class RunningStats:
    # Media y desviacion estandar calculadas sobre la marcha (algoritmo de Welford),
    # asi no hay que guardar en memoria las curvas de todas las realizaciones.
    # Anda con arrays: cada punto k de la curva lleva su propia media.

    def __init__(self):
        self.count = 0
        self.mean = None
        self.sq_dev = None   # acumula (x - media vieja) * (x - media nueva)

    def update(self, x):
        x = np.asarray(x, dtype=float)
        if self.mean is None:
            self.mean = np.zeros_like(x)
            self.sq_dev = np.zeros_like(x)
        self.count += 1
        delta = x - self.mean
        self.mean += delta / self.count
        self.sq_dev += delta * (x - self.mean)

    @property
    def sd(self):
        if self.count < 2:
            return np.zeros_like(self.mean)
        # dividimos por n-1 porque es la desviacion muestral
        return np.sqrt(self.sq_dev / (self.count - 1))


class MajorizationEnsemble(Experiment):
    name = 'majorization_ensemble'
    """
    Corre `algo` muchas veces con seeds distintas y promedia sus curvas de Lorenz.

    algo:         algoritmo ya construido que tenga reseed(), ej. RandomCircuit(n=6, gate_set='CliffordT')
    realizations: cuantas realizaciones promediar
    seed:         seed madre, de ahi salen las seeds de cada realizacion
    keep:         cuantas corridas completas guardar en el resultado (el promedio usa todas igual)
    """

    def __init__(self, algo, realizations: int = 500, seed: int = None, keep: int = 25):
        self.algo = algo
        self.realizations = int(realizations)
        self.seed = seed
        self.keep = int(keep)

    def run(self, verbosity: int = 1) -> MajorizationStats:
        result = MajorizationStats(repr(self.algo), keep=self.keep)
        result.realizations = self.realizations
        result.label = self._legend_label()

        # una seed independiente para cada realizacion, todas sacadas de self.seed
        seeds = np.random.SeedSequence(self.seed).spawn(self.realizations)

        curve_stats = None   # un RunningStats por cada estado guardado
        crossings = None     # para cada par de pasos seguidos: en cuantas realizaciones se cruzan las curvas
        pmax_stats = RunningStats()

        for r in range(self.realizations):
            run = self.algo.reseed(seeds[r]).run(verbosity=0)
            probs = [state.probabilities for state in run.states]
            curves = [lorenz_curve(p) for p in probs]

            # recien despues de la primera corrida sabemos cuantos pasos hay
            if curve_stats is None:
                n_steps = len(curves)
                dim = len(probs[0])   # 2^n
                curve_stats = [RunningStats() for _ in range(n_steps)]
                crossings = np.zeros(n_steps - 1)
                result._n_qubits = run.n_qubits
                result.k_grid = np.arange(dim + 1) / dim
                result.recorded_gate_counts = self._gate_counts(n_steps)

            for j, curve in enumerate(curves):
                curve_stats[j].update(curve)

            # Dos curvas se cruzan si la resta cambia de signo: para algun k una
            # queda arriba y para otro k queda abajo, o sea ninguna mayoriza a la otra.
            # El 1e-9 es para no contar como cruce un error de redondeo.
            for j in range(1, n_steps):
                diff = curves[j] - curves[j - 1]
                if diff.min() < -1e-9 and diff.max() > 1e-9:
                    crossings[j - 1] += 1

            pmax_stats.update(probs[-1].max())

            if r < self.keep:
                result.add(run)

            if verbosity >= 1:
                print_progress_bar(r + 1, self.realizations, label='realizations')

        result.avg_lorenz = np.stack([stats.mean for stats in curve_stats])
        result.sd_lorenz = np.stack([stats.sd for stats in curve_stats])

        # Mayorizacion decreciente en promedio: la curva promedio del paso j-1 tiene
        # que estar arriba (o igual) de la del paso j para todo k. Guardamos la peor
        # diferencia de cada par; si da >= 0 (salvo ruido) se cumple.
        avg = result.avg_lorenz
        result.avg_persistence = np.array([float(np.min(avg[j - 1] - avg[j])) for j in range(1, len(avg))])
        result.crossing_rate = crossings / self.realizations
        result.final_avg_pmax = float(pmax_stats.mean)
        result.final_sd_pmax = float(pmax_stats.sd)

        if verbosity >= 1:
            print()
            self._print_summary(result)
        return result

    def _legend_label(self) -> str:
        gate_set = getattr(self.algo, 'gate_set', None)
        if gate_set is None:
            return type(self.algo).__name__
        # (RS) cuando arranca de un producto de qubits random en vez de |0...0⟩
        if getattr(self.algo, 'initial_state', 'zero') == 'random_product':
            return f'{gate_set.name} (RS)'
        return gate_set.name

    def _gate_counts(self, n_steps: int) -> list[int]:
        # cuantas compuertas lleva el circuito en cada estado guardado: 0, re, 2re, ...
        # y el ultimo se corta en steps si steps no es multiplo de record_every
        record_every = int(getattr(self.algo, 'record_every', 1))
        steps = getattr(self.algo, 'steps', record_every * (n_steps - 1))
        return [min(j * record_every, steps) for j in range(n_steps)]

    def _print_summary(self, result: MajorizationStats) -> None:
        print(f'  {result.algo_label}, {result.realizations} realizations')
        print(f'  max sigma[F(k)] = {float(result.sd_lorenz.max()):.4f}')
        print(f'  worst gap between averaged curves = {float(result.avg_persistence.min()):+.4f}')
