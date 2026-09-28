from experiments.experiment import Experiment
from models import RunHistory
from models.state import MixedQuantumState
from shell_aesthetics import Colors
from utils.printers import StepPrinter, printer_for


class Shots(Experiment):
    name = 'shots'
    """
    Runs an algorithm experimentally for k = 1..algo.steps steps, collecting
    the shot-sampled state at each step into a RunHistory.

    algo: a constructed algorithm instance, e.g. Grover(n=5, m=2)
    s:    shots per step
    """

    def __init__(self, algo, s: int = 1024):
        self.algo = algo
        self.s = s

    def run(self, verbosity: int = 1) -> RunHistory:
        algo, s = self.algo, self.s
        n         = algo.n
        max_steps = algo.steps

        run_history = self._record_history(algo, n, max_steps)
        out = printer_for(verbosity, StepPrinter, title='Step', total=max_steps,
                          rows={'final': Colors.FUCHSIA}, metric=_p_max)

        initial_result = algo.with_steps(0).run_experimental(shots=s)
        initial_state = MixedQuantumState.from_result(initial_result, n_qubits=n, label='initial')
        run_history.register_initial(initial_state)

        for k in range(1, max_steps + 1):
            result = algo.with_steps(k).run_experimental(shots=s)
            state  = MixedQuantumState.from_result(result, n_qubits=n, label=f'step {k}')

            out.step(k, state)
            run_history.register_step(state)

        out.circuit(algo._build_circuit())
        return run_history


def _p_max(state) -> tuple[str, float]:
    p = float(state.probabilities.max())
    return f'P(max) = {p:.4f}', p
