from models.state import QuantumState
from shell_aesthetics import Colors, cprint


def bar(prob: float, width: int = 24) -> str:
    filled = round(prob * width)
    return "█" * filled + "░" * (width - filled)


def print_progress_bar(done: int, total: int, label: str = '') -> None:
    tail = f'  {label}' if label else ''
    print(f"\r  {done}/{total}  {bar(done / total if total else 1.0)}{tail}  ", end='', flush=True)


def majorization_summary(result) -> list[str]:
    return [f'  {result.algo_label}, {result.realizations} realizations',
            f'  max sigma[F(k)] = {float(result.sd_lorenz.max()):.4f}',
            f'  worst gap between averaged curves = {float(result.avg_persistence.min()):+.4f}']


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


def robustness_summary(result, decimals: int = 3) -> list[str]:
    """Los dos umbrales de un barrido de robustez.

    `decimals` es parametro porque los umbrales por compuerta viven tres ordenes
    de magnitud por debajo de los por iteracion, y con tres decimales se
    redondean a 0.000.
    """
    ratio = (result.delta_adv / result.delta_maj
             if result.delta_maj and result.delta_adv is not None else None)
    fmt = lambda v, d=decimals: f'{v:.{d}f}' if v is not None else 'None'
    width = decimals + 4
    # p_min queda en None cuando el barrido no compara contra un umbral de ventaja
    return [f"{'n':>3}  {'noise_type':<20}  {'p_min':>6}  "
            f"{'δ_maj':>{width}}  {'δ_adv':>{width}}  {'ratio':>6}",
            f"{result.n:>3}  {result.noise_type:<20}  {fmt(result.p_min, 3):>6}  "
            f"{fmt(result.delta_maj):>{width}}  {fmt(result.delta_adv):>{width}}  "
            f"{f'{ratio:.1f}' if ratio is not None else 'N/A':>6}"]


def sweep_metric(result):
    """El metric de los barridos de robustez. Recibe el delta y la corrida recien
    agregada, y devuelve lo que la barra muestra delante, pmax y si la flecha se rompio."""
    def metric(delta, run):
        pmax, broken = result.pmax_of(run), result.arrow_broken_of(run)
        return [(Colors.RST,     f'δ={delta:.4f}  '),
                (Colors.FUCHSIA, f'pmax={pmax:.3f} {bar(pmax, 16)}'),
                (Colors.RST,     '  arrow='),
                (Colors.RED if broken else Colors.TEAL, 'broken' if broken else 'ok    '),
                (Colors.RST,     '  ')]
    return metric


# ── Printers ─────────────────────────────────────────────────────────────────
# Los algoritmos y experimentos llaman siempre a los mismos metodos, sin mirar
# la verbosidad. Cada nivel es una clase que pisa solo lo que ese nivel muestra,
# y printer_for() es el unico lugar donde se decide cual toca.

class Printer:
    """Verbosidad 0, no imprime nada. Es la base de los demas."""

    def __init__(self, **params):
        pass

    def header(self, *parts): pass
    def step(self, k, *states): pass
    def row(self, label, text, prob=None, color=Colors.FUCHSIA): pass
    def histogram(self, state): pass
    def summary(self, *lines): pass
    def circuit(self, circuit): pass


class _Visible(Printer):
    """Lo que los printers que muestran algo tienen en comun."""

    def circuit(self, circuit):
        print_circuit(circuit)


class StepPrinter(_Visible):
    """Verbosidad 1 para las corridas que se leen paso a paso. Cada step()
    imprime una seccion y una fila por cada estado que recibe.

    rows:   {etiqueta: color}, una por estado y en el mismo orden. La etiqueta
            puede usar {k}, el numero de paso que recibe step()
    metric: estado -> (texto, probabilidad). Si la probabilidad no es None se
            dibuja la barra. Solo se llama cuando se imprime
    title:  la palabra de la seccion ('Iteration', 'Capa'). Sin title no hay seccion
    total:  la cantidad de pasos, para el k/total de la seccion
    marked: los indices que el histograma resalta
    """

    def __init__(self, rows: dict, metric, title: str | None = None,
                 total: int | None = None, marked=()):
        self.rows, self.metric = rows, metric
        self.title, self.total, self.marked = title, total, marked
        # todas las etiquetas al mismo ancho, asi las barras quedan alineadas
        self.width = max(len(label.format(k=0)) for label in rows)

    def header(self, *parts):
        cprint([(Colors.TEAL, '  '.join(parts) + '\n')])

    def step(self, k, *states):
        if self.title:
            cprint([(Colors.TEAL, f"── {self.title} {k}/{self.total} {'─' * 28}")])
        for (label, color), state in zip(self.rows.items(), states):
            text, prob = self.metric(state)
            self.row(label.format(k=k), text, prob, color)

    def row(self, label, text, prob=None, color=Colors.FUCHSIA):
        parts = [(color, f'  {label:<{self.width}} │'), (Colors.RST, f' {text}')]
        if prob is not None:
            parts += [(Colors.RST, '  '), (color, bar(prob))]
        cprint(parts)

    def summary(self, *lines):
        for line in lines:
            cprint([(Colors.VIOLET, line)])


class VerboseStepPrinter(StepPrinter):
    """Verbosidad 2, lo mismo mas el histograma del ultimo estado de cada paso."""

    def step(self, k, *states):
        super().step(k, *states)
        self.histogram(states[-1])

    def histogram(self, state):
        print_histograma(state, self.marked)


class ProgressPrinter(_Visible):
    """Verbosidad 1 para las corridas largas, una barra que se redibuja en la
    misma linea. No tiene version verbose, en -v se ve igual.

    total:  cuantas unidades tiene la corrida
    label:  lo que se cuenta ('realizations'), va despues de la barra
    metric: recibe lo mismo que step() despues de `done` y devuelve los
            fragmentos (color, texto) que van delante de la barra. Solo se
            llama cuando se imprime
    """

    def __init__(self, total: int, label: str = '', metric=lambda *items: []):
        self.total, self.label, self.metric = total, label, metric

    def step(self, done, *items):
        tail = f'  {self.label}' if self.label else ''
        # el \r va aparte porque prompt_toolkit lo saca de los fragmentos
        print('\r', end='')
        cprint([(Colors.RST, '  '), *self.metric(*items),
                (Colors.RST, f'{bar(done / self.total, 20)} [{done}/{self.total}]{tail}  ')],
               end='', flush=True)

    def summary(self, *lines):
        print()   # cierra la linea de la barra
        for line in lines:
            print(line)


_VERBOSE = {StepPrinter: VerboseStepPrinter}


def printer_for(verbosity: int, kind: type = StepPrinter, **params) -> Printer:
    """El printer del tipo `kind` que corresponde a la verbosidad. Los niveles
    son 0 (Printer, callado), 1 (kind) y 2 (su version verbose, si tiene)."""
    levels = (Printer, kind, _VERBOSE.get(kind, kind))
    return levels[max(0, min(verbosity, 2))](**params)
