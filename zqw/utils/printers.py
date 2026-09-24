from models.state import QuantumState
from shell_aesthetics import Colors, cprint


def bar(prob: float, width: int = 24) -> str:
    filled = round(prob * width)
    return "█" * filled + "░" * (width - filled)


def print_initial(state: QuantumState, sol_indices: list[int]) -> None:
    cprint([(Colors.TEAL, f"── Initial {'─' * 33}")])
    print_histograma(state, sol_indices)


def print_header(n: int, m: int, steps: int, marked_label: str) -> None:
    cprint([(Colors.TEAL, f"n={n}  m={m}  steps={steps}  solution: {marked_label}\n")])


def print_iteration(i: int, steps: int, marked_label: str, p_ora: float, p_diff: float) -> None:
    cprint([
        (Colors.TEAL,    f"── Iteration {i + 1}/{steps} {'─' * 28}\n"),
        (Colors.VIOLET,  '  after oracle    │'),
        (Colors.RST,     f' P({marked_label}) = {p_ora:.4f}  '),
        (Colors.VIOLET,  f'{bar(p_ora)}\n'),
        (Colors.FUCHSIA, '  after diffusion │'),
        (Colors.RST,     f' P({marked_label}) = {p_diff:.4f}  '),
        (Colors.FUCHSIA, bar(p_diff)),
    ])


def print_sweep_progress(i: int, total: int, delta: float, pmax: float, arrow_broken: bool) -> None:
    _FUCHSIA = '\033[1;35m'
    _RED     = '\033[1;31m'
    _TEAL    = '\033[1;36m'
    _RST     = '\033[0m'
    arrow_color = _RED if arrow_broken else _TEAL
    arrow_label = 'broken' if arrow_broken else 'ok    '
    sweep_bar   = bar((i + 1) / total, width=20)
    print(
        f'\r  δ={delta:.4f}  '
        f'{_FUCHSIA}pmax={pmax:.3f} {bar(pmax, 16)}{_RST}  '
        f'arrow={arrow_color}{arrow_label}{_RST}  '
        f'{sweep_bar} [{i+1}/{total}]',
        end='', flush=True,
    )


def print_rep_progress(k: int, steps: int, rep: int, total_reps: int) -> None:
    frac = rep / total_reps
    filled = round(frac * 24)
    progress = "█" * filled + "░" * (24 - filled)
    print(f"\r  step {k}/{steps}  rep {rep}/{total_reps}  {progress}  ", end='', flush=True)


def print_progress_bar(done: int, total: int, label: str = '') -> None:
    tail = f'  {label}' if label else ''
    print(f"\r  {done}/{total}  {bar(done / total if total else 1.0)}{tail}  ", end='', flush=True)


def print_majorization_summary(result) -> None:
    print(f'  {result.algo_label}, {result.realizations} realizations')
    print(f'  max sigma[F(k)] = {float(result.sd_lorenz.max()):.4f}')
    print(f'  worst gap between averaged curves = {float(result.avg_persistence.min()):+.4f}')


def print_step(k: int, steps: int, marked_label: str, p_marked: float) -> None:
    cprint([(Colors.TEAL, f"── Step {k}/{steps} {'─' * 28}")])
    cprint([
        (Colors.FUCHSIA, '  final │'),
        (Colors.RST,     f' P({marked_label}) = {p_marked:.4f}  '),
        (Colors.FUCHSIA, bar(p_marked)),
    ])


def print_circuit(circuit) -> None:
    cprint([(Colors.TEAL, f"── Circuit {'─' * 31}")])
    print(circuit.draw('text'))
    print()


def print_histograma(state: QuantumState, sol_indices: list[int]) -> None:
    n = state.n_qubits
    marked = set(sol_indices)
    for i, prob in enumerate(state.probabilities):
        label = f"|{format(i, f'0{n}b')}⟩"
        color = Colors.FUCHSIA if i in marked else Colors.RST
        cprint([
            (Colors.RST, f'  {label} '),
            (color,      bar(float(prob), width=60)),
            (Colors.RST, f' {prob:.4f}'),
        ])


def print_robustness_summary(result, decimals: int = 3) -> None:
    """Los dos umbrales de un barrido de robustez.

    `decimals` es parametro porque los umbrales por compuerta viven tres ordenes
    de magnitud por debajo de los por iteracion, y con tres decimales se
    redondean a 0.000.
    """
    ratio = (result.delta_adv / result.delta_maj
             if result.delta_maj and result.delta_adv is not None else None)
    fmt = lambda v: f'{v:.{decimals}f}' if v is not None else 'None'
    width = decimals + 4
    print(f"{'n':>3}  {'noise_type':<20}  {'p_min':>6}  "
          f"{'δ_maj':>{width}}  {'δ_adv':>{width}}  {'ratio':>6}")
    print(f"{result.n:>3}  {result.noise_type:<20}  {result.p_min:>6.3f}  "
          f"{fmt(result.delta_maj):>{width}}  {fmt(result.delta_adv):>{width}}  "
          f"{f'{ratio:.1f}' if ratio is not None else 'N/A':>6}")
