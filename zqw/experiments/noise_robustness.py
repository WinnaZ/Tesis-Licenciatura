import numpy as np

from algorithms.Grover import Grover, optimal_iterations, random_solutions
from experiments.experiment import Experiment
from models.multi_run_history import MultiRunHistory
from noise.AmplitudeDamping import AmplitudeDamping
from noise.Depolarization import Depolarization
from utils.majorization import majorization_persistence, p_min_advantage
from utils.printers import print_sweep_progress

_NOISE_CLASSES = {
    'depolarizing':      (Depolarization,    'p'),
    'amplitude_damping': (AmplitudeDamping,  'gamma'),
}


class NoiseRobustness(Experiment):
    def __init__(self, n: int, noise_type: str = 'depolarizing',
                 delta_max: float = 0.004, delta_step: float = 1e-4):
        if noise_type not in _NOISE_CLASSES:
            raise ValueError(f"noise_type must be one of {list(_NOISE_CLASSES)}")
        self.n = n
        self.noise_type = noise_type
        self.delta_values = list(np.arange(0, delta_max + delta_step / 2, delta_step))
        self.solutions = random_solutions(n, 1)
        self.optimal_steps = optimal_iterations(n, 1)
        self.sol_indices = [sum(b << k for k, b in enumerate(sol)) for sol in self.solutions]

    def run(self, verbosity: int = 1) -> MultiRunHistory:
        noise_cls, noise_param = _NOISE_CLASSES[self.noise_type]
        p_min = p_min_advantage(self.n)
        result = MultiRunHistory(self.n, self.noise_type, p_min, self.delta_values)

        for i, delta in enumerate(self.delta_values):
            noise = noise_cls(**{noise_param: delta})
            _, history = Grover(
                n=self.n, steps=self.optimal_steps,
                solutions=self.solutions, noise=noise,
            ).grover_alorithm()
            probs_seq = [history.initial_state.probabilities] + [
                step.final_state.probabilities for step in history.steps
            ]
            m_values = [
                majorization_persistence(probs_seq[k - 1], probs_seq[k])
                for k in range(1, len(probs_seq))
            ]
            arrow_broken = any(m < 0 for m in m_values)
            pmax = max(
                float(sum(p[idx] for idx in self.sol_indices))
                for p in probs_seq[1:]
            )
            result.register(history, pmax, arrow_broken)

            if result.delta_maj is None and arrow_broken:
                result.delta_maj = delta
            if result.delta_adv is None and pmax <= p_min:
                result.delta_adv = delta

            if verbosity >= 1:
                print_sweep_progress(i, len(self.delta_values), delta, pmax, arrow_broken)

        if verbosity >= 1:
            print()
            self._print_summary(result)

        return result

    def _print_summary(self, result: MultiRunHistory) -> None:
        ratio = (
            f'{result.delta_adv / result.delta_maj:.1f}'
            if result.delta_maj and result.delta_adv else 'N/A'
        )
        header = f"{'n':>3}  {'noise_type':<20}  {'p_min':>6}  {'δ_maj':>7}  {'δ_adv':>7}  {'ratio':>6}"
        row = (
            f"{result.n:>3}  {result.noise_type:<20}  {result.p_min:>6.3f}  "
            f"{str(result.delta_maj or 'None'):>7}  {str(result.delta_adv or 'None'):>7}  {ratio:>6}"
        )
        print(header)
        print(row)
