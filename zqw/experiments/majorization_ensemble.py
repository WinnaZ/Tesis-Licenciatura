import numpy as np

from experiments.experiment import Experiment
from models.majorization_stats import MajorizationStats
from noise.IdentityNoise import IdentityNoise
from utils.majorization import lorenz_curve
from utils.printers import print_progress_bar, print_majorization_summary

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


class MajorizationEnsemble(Experiment):
    name = 'majorization_ensemble'
    """
    Corre `algo` muchas veces con seeds distintas y promedia sus curvas de Lorenz.

    algo:         algoritmo ya construido que tenga reseed(), ej. RandomCircuit(n=6, gate_set='CliffordT')
    realizations: cuantas realizaciones promediar
    seed:         seed madre, de ahi salen las seeds de cada realizacion
    keep:         cuantas corridas completas guardar en el resultado (el promedio usa todas igual)
    """

    def __init__(self, algo, realizations: int = 500, seed: int | None = None, keep: int = 25):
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

        # Sumamos las curvas y sus cuadrados sobre la marcha, asi no hay que guardar
        # en memoria las curvas de todas las realizaciones. Todo vive en [0, 1],
        # asi que la resta de E[x^2] - E[x]^2 no pierde precision en float64.
        curve_sum = None     # (S, N+1), suma de las curvas de cada estado guardado
        curve_sq = None      # (S, N+1), suma de sus cuadrados
        crossings = None     # para cada par de pasos seguidos: en cuantas realizaciones se cruzan las curvas
        pmax = []

        for r in range(self.realizations):
            run = self.algo.reseed(seeds[r]).run(verbosity=0)
            probs = [state.probabilities for state in run.states]
            curves = np.stack([lorenz_curve(p) for p in probs])

            # recien despues de la primera corrida sabemos cuantos pasos hay
            if curve_sum is None:
                n_steps = len(curves)
                dim = len(probs[0])   # 2^n
                curve_sum = np.zeros_like(curves)
                curve_sq = np.zeros_like(curves)
                crossings = np.zeros(n_steps - 1)
                result._n_qubits = run.n_qubits
                result.k_grid = np.arange(dim + 1) / dim
                result.recorded_gate_counts = self._gate_counts(n_steps)

            curve_sum += curves
            curve_sq += curves ** 2

            # Dos curvas se cruzan si la resta cambia de signo: para algun k una
            # queda arriba y para otro k queda abajo, o sea ninguna mayoriza a la otra.
            # El 1e-9 es para no contar como cruce un error de redondeo.
            for j in range(1, n_steps):
                diff = curves[j] - curves[j - 1]
                if diff.min() < -1e-9 and diff.max() > 1e-9:
                    crossings[j - 1] += 1

            pmax.append(float(probs[-1].max()))

            if r < self.keep:
                result.add(run)

            if verbosity >= 1:
                print_progress_bar(r + 1, self.realizations, label='realizations')

        R = self.realizations
        result.avg_lorenz = curve_sum / R
        # desviacion muestral (dividimos por R-1); el clip saca los -1e-17 de redondeo
        variance = np.clip(curve_sq / R - result.avg_lorenz ** 2, 0.0, None)
        result.sd_lorenz = np.sqrt(variance * R / (R - 1)) if R > 1 else np.zeros_like(variance)

        # Mayorizacion decreciente en promedio: la curva promedio del paso j-1 tiene
        # que estar arriba (o igual) de la del paso j para todo k. Guardamos la peor
        # diferencia de cada par; si da >= 0 (salvo ruido) se cumple.
        avg = result.avg_lorenz
        result.avg_persistence = np.array([float(np.min(avg[j - 1] - avg[j])) for j in range(1, len(avg))])
        result.crossing_rate = crossings / self.realizations
        result.final_avg_pmax = float(np.mean(pmax))
        result.final_sd_pmax = float(np.std(pmax, ddof=1)) if R > 1 else 0.0

        if verbosity >= 1:
            print()
            print_majorization_summary(result)
        return result

    def _legend_label(self) -> str:
        gate_set = getattr(self.algo, 'gate_set', None)
        label = type(self.algo).__name__ if gate_set is None else gate_set.name
        # (RS) cuando arranca de un producto de qubits random en vez de |0...0⟩
        if getattr(self.algo, 'initial_state', 'zero') == 'random_product':
            label += ' (RS)'
        # el ruido va en la etiqueta, si no una corrida ruidosa y una limpia se ven iguales
        noise = getattr(self.algo, 'noise', None)
        if noise is not None and not isinstance(noise, IdentityNoise):
            label += f' {type(noise).__name__}({noise.delta})'
        return label

    def _gate_counts(self, n_steps: int) -> list[int]:
        # cuantas compuertas lleva el circuito en cada estado guardado: 0, re, 2re, ...
        # y el ultimo se corta en steps si steps no es multiplo de record_every
        record_every = int(getattr(self.algo, 'record_every', 1))
        steps = getattr(self.algo, 'steps', record_every * (n_steps - 1))
        return [min(j * record_every, steps) for j in range(n_steps)]
