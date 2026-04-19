import cmd
import readline
import atexit
import os

from shell_aesthetics import intro as _intro, _R, _TEAL, _VIOLET, _FUCHSIA, _G, _E
from context import ALGORITHMS, GRAPHS, namespace as _namespace

# This saves the user history behond a session
_HISTORY = os.path.expanduser('~/.zoe_quantum_history')
try:
    readline.read_history_file(_HISTORY)
except FileNotFoundError:
    pass
readline.set_history_length(1000)
atexit.register(readline.write_history_file, _HISTORY)


class QuantumZoeShell(cmd.Cmd):
    intro = _intro

    prompt = f'{_TEAL}>{_VIOLET}>{_FUCHSIA}>{_R} '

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

    #autocomplete: include namespace names alongside shell commands
    def completenames(self, text, *ignored):
        cmds = super().completenames(text, *ignored)
        ns = [k for k in _namespace if k.startswith(text) and k not in cmds]
        return cmds + ns

    def completedefault(self, text, *_):
        return [k for k in _namespace if k.startswith(text)]

    # commands
    def do_list_algorithms(self, _):
        """List all available quantum algorithms."""
        for name, entry in ALGORITHMS.items():
            desc = (entry['fn'].__doc__ or '').strip().splitlines()[0]
            print(f'  {_G}{name:<20}{_R} {desc}')

    def do_list_graphs(self, _):
        """List all available graphing functions."""
        for name, entry in GRAPHS.items():
            desc = (entry['fn'].__doc__ or '').strip().splitlines()[0]
            print(f'  {_G}{name:<20}{_R} {desc}')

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
        result = entry['fn'](**kwargs).run()
        outputs = getattr(entry['fn'], 'outputs', None)
        if outputs and isinstance(result, tuple):
            for name, val in zip(outputs, result):
                _namespace[name] = val
        else:
            _namespace['result'] = result
            outputs = ('result',)
        print(f'{_G}Saved to circ and history.{_R}')

    def do_graph(self, line):
        """graph <name>  — plot a graph for the latest run"""
        name = line.strip()
        if not name:
            print(f'Usage: graph <name>\nGraphs: {", ".join(GRAPHS)}')
            return
        entry = GRAPHS.get(name)
        if entry is None:
            print(f'{_E}Unknown graph "{name}". Try: {", ".join(GRAPHS)}{_R}')
            return
        if 'history' not in _namespace:
            print(f'{_E}No run yet. Use: run <algorithm> <n> [steps]{_R}')
            return
        entry['fn'](_namespace['history']).plot()

    def do_EOF(self, line):
        print("\nBye!")
        return True


if __name__ == '__main__':
    QuantumZoeShell().cmdloop()
