import cmd
import readline
import atexit
import os

from Grover import run_grover, _optimal_iterations
from graphing_utils import plot_amplitud, plot_lorenz
from ascii_art import intro as _intro

# ── history ──────────────────────────────────────────────────────────────────
_HISTORY = os.path.expanduser('~/.zoe_quantum_history')
try:
    readline.read_history_file(_HISTORY)
except FileNotFoundError:
    pass
readline.set_history_length(1000)
atexit.register(readline.write_history_file, _HISTORY)

# ── registries ───────────────────────────────────────────────────────────────
ALGORITHMS = {
    'grover': {
        'fn': run_grover,
        'desc': 'Grover search — grover_measured(n, steps)',
        'extras': {'_optimal_iterations': _optimal_iterations},
    },
}

GRAPHS = {
    'plot_amplitud': {
        'fn': plot_amplitud,
        'desc': 'Amplitude bar chart with slider and GIF export',
    },
    'plot_lorenz': {
        'fn': plot_lorenz,
        'desc': 'Lorenz diagram of probability concentration per step',
    },
}

_namespace = {name: entry['fn'] for name, entry in GRAPHS.items()}
for entry in ALGORITHMS.values():
    _namespace[entry['fn'].__name__] = entry['fn']
    _namespace.update(entry.get('extras', {}))

# ── colors ───────────────────────────────────────────────────────────────────
_R       = '\001\033[0m\002'
_TEAL    = '\001\033[1;36m\002'
_VIOLET  = '\001\033[1;38;5;93m\002'
_FUCHSIA = '\001\033[1;38;5;201m\002'
_G = '\001\033[0;32m\002'
_E = '\001\033[0;31m\002'


class QuantumZoeShell(cmd.Cmd):
    intro = _intro

    prompt = f'{_TEAL}>{_VIOLET}>{_FUCHSIA}>{_R} '

    # ── eval loop ────────────────────────────────────────────────────────────
    def default(self, line):
        try:
            result = eval(line, _namespace)
            if result is not None:
                print(f'{_G}{result}{_R}')
        except SyntaxError:
            try:
                exec(line, _namespace)
            except Exception as e:
                print(f'{_E}{type(e).__name__}: {e}{_R}')
        except Exception as e:
            print(f'{_E}{type(e).__name__}: {e}{_R}')

    #autocomplete: include namespace names alongside shell commands ────────
    def completenames(self, text, *ignored):
        cmds = super().completenames(text, *ignored)
        ns = [k for k in _namespace if k.startswith(text) and k not in cmds]
        return cmds + ns

    def completedefault(self, text, *_):
        return [k for k in _namespace if k.startswith(text)]

    # ── commands ─────────────────────────────────────────────────────────────
    def do_list_algorithms(self, _):
        """List all available quantum algorithms."""
        for name, entry in ALGORITHMS.items():
            print(f'  {_G}{name:<20}{_R} {entry["desc"]}')

    def do_list_graphs(self, _):
        """List all available graphing functions."""
        for name, entry in GRAPHS.items():
            print(f'  {_G}{name:<20}{_R} {entry["desc"]}')

    def do_run(self, line):
        """run <algorithm> <n> [steps]  — run an algorithm with n qubits"""
        parts = line.split()
        if len(parts) < 2:
            print(f'Usage: run <algorithm> <n> [steps]\nAlgorithms: {", ".join(ALGORITHMS)}')
            return
        algo_name, *rest = parts
        entry = ALGORITHMS.get(algo_name)
        if entry is None:
            print(f'{_E}Unknown algorithm "{algo_name}". Try: {", ".join(ALGORITHMS)}{_R}')
            return
        try:
            n = int(rest[0])
            steps = int(rest[1]) if len(rest) > 1 else None
        except ValueError:
            print(f'Usage: run <algorithm> <n> [steps]')
            return
        kwargs = {'n': n, 'steps': steps} if steps is not None else {'n': n}
        print(f'Running {algo_name}: n={n}, steps={steps or "optimal"}...')
        _namespace['circ'], _namespace['history'] = entry['fn'](**kwargs)
        print(f'{_G}Saved to circ and history.{_R}')

    def do_graph_lorenz(self, _):
        """Graph the Lorenz curve of the latest run."""
        if 'history' not in _namespace:
            print(f'{_E}No run yet. Use: run <algorithm> <n> [steps]{_R}')
            return
        plot_lorenz(_namespace['history'])

    def do_graph_amplitud(self, _):
        """Graph the amplitude chart of the latest run."""
        if 'history' not in _namespace:
            print(f'{_E}No run yet. Use: run <algorithm> <n> [steps]{_R}')
            return
        plot_amplitud(_namespace['history'])

    def do_EOF(self, line):
        print("\nBye!")
        return True


if __name__ == '__main__':
    QuantumZoeShell().cmdloop()
