import cmd
import os
import sys

_VENV_PYTHON = os.path.expanduser('~/.virtualenvs/tesis/bin/python3')
if os.path.exists(_VENV_PYTHON) and sys.executable != _VENV_PYTHON:
    os.execv(_VENV_PYTHON, [_VENV_PYTHON] + sys.argv)

from prompt_toolkit import PromptSession
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.history import FileHistory
from prompt_toolkit.shortcuts.prompt import CompleteStyle


class _CmdCompleter(Completer):
    def __init__(self, shell):
        self.shell = shell

    def get_completions(self, document, complete_event):
        text = document.text_before_cursor
        words = text.split()
        at_new_word = text.endswith(' ')

        if not words or (not at_new_word and len(words) == 1):
            prefix = words[0] if words else ''
            for c in self.shell.completenames(prefix, text, 0, len(prefix)):
                yield Completion(c, start_position=-len(prefix))
        else:
            cmd_name = words[0]
            prefix = '' if at_new_word else words[-1]
            begidx = len(text) - len(prefix)
            fn = getattr(self.shell, f'complete_{cmd_name}', self.shell.completedefault)
            for c in fn(prefix, text, begidx, len(text)):
                yield Completion(c, start_position=-len(prefix))

from shell_aesthetics import intro as _intro, _R, _G, _E, _TEAL, _VIOLET, _FUCHSIA, prompt as _PROMPT, completion_style as _STYLE
from context import ALGORITHMS, GRAPHS, EXPERIMENTS, namespace as _namespace

_HISTORY = os.path.expanduser('~/.zoe_quantum_history')


class QuantumZoeShell(cmd.Cmd):
    intro  = _intro
    prompt = f'{_TEAL}>{_VIOLET}>{_FUCHSIA}>{_R} '

    def cmdloop(self, intro=None):
        session = PromptSession(
            history=FileHistory(_HISTORY),
            auto_suggest=AutoSuggestFromHistory(),
            completer=_CmdCompleter(self),
            enable_history_search=True,
            complete_while_typing=False,
            complete_style=CompleteStyle.MULTI_COLUMN,
            style=_STYLE,
        )
        self.preloop()
        print(self.intro)
        while True:
            try:
                line = session.prompt(_PROMPT)
                self.onecmd(line)
            except KeyboardInterrupt:
                print()
                continue
            except EOFError:
                print('\nByeeee!')
                break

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

    def completenames(self, text, *ignored):
        cmds = super().completenames(text, *ignored)
        ns   = [k for k in _namespace if k.startswith(text) and not k.startswith('_') and k not in cmds]
        return cmds + ns

    def completedefault(self, text, *_):
        return [k for k in _namespace if k.startswith(text) and not k.startswith('_')]

    def complete_graph(self, text, line, begidx, _):
        args = line[:begidx].split()
        if len(args) == 1:
            return [k for k in GRAPHS if k.startswith(text)]
        if len(args) == 2:
            return [k for k in _namespace if k.startswith(text) and not k.startswith('_')]
        return []

    def complete_run(self, text, line, begidx, _):
        if len(line[:begidx].split()) == 1:
            return [k for k in ALGORITHMS if k.startswith(text)]
        return []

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
            n     = int(rest[0])
            steps = int(rest[1]) if len(rest) > 1 else None
        except ValueError:
            print('Usage: run <algorithm> <n> [steps]')
            return
        kwargs = {'n': n, 'steps': steps} if steps is not None else {'n': n}
        print(f'Running {algo_name}: n={n}, steps={steps or "optimal"}...')
        try:
            result = entry['fn'](**kwargs).run()
        except Exception:
            import traceback; traceback.print_exc(); return
        if hasattr(result, '_fields'):
            outputs = tuple(f'{algo_name}_{f}' for f in result._fields)
            for name, val in zip(outputs, result):
                _namespace[name] = val
        else:
            _namespace['result'] = result
            outputs = ('result',)
        _namespace['_last_algo'] = algo_name
        print(f'{_G}Saved: {", ".join(outputs)}{_R}')

    def complete_experiment(self, text, line, begidx, _):
        if len(line[:begidx].split()) == 1:
            return [k for k in EXPERIMENTS if k.startswith(text)]
        return []

    def do_experiment(self, line):
        """experiment <name> <n> <s>  — run an experiment with n qubits and s shots per step"""
        parts = line.split()
        if len(parts) < 3:
            print(f'Usage: experiment <name> <n> <s>\nExperiments: {", ".join(EXPERIMENTS)}')
            return
        exp_name, *rest = parts
        entry = EXPERIMENTS.get(exp_name)
        if entry is None:
            print(f'{_E}Unknown experiment "{exp_name}". Try: {", ".join(EXPERIMENTS)}{_R}')
            return
        try:
            n, s = int(rest[0]), int(rest[1])
        except ValueError:
            print('Usage: experiment <name> <n> <s>')
            return
        print(f'Running experiment {exp_name}: n={n}, s={s} shots per step...')
        try:
            result = entry['fn'](n=n, s=s).run()
        except Exception:
            import traceback; traceback.print_exc(); return
        if hasattr(result, '_fields'):
            outputs = tuple(f'{exp_name}_{f}' for f in result._fields)
            for name, val in zip(outputs, result):
                _namespace[name] = val
        else:
            _namespace['result'] = result
            outputs = ('result',)
        print(f'{_G}Saved: {", ".join(outputs)}{_R}')

    def do_graph(self, line):
        """graph <name> <variable>  — plot a graph using a namespace variable"""
        parts = line.split()
        if len(parts) < 2:
            print(f'Usage: graph <name> <variable>\nGraphs: {", ".join(GRAPHS)}')
            return
        name, var = parts[0], parts[1]
        entry = GRAPHS.get(name)
        if entry is None:
            print(f'{_E}Unknown graph "{name}". Try: {", ".join(GRAPHS)}{_R}')
            return
        if var not in _namespace:
            print(f'{_E}Unknown variable "{var}".{_R}')
            return
        try:
            entry['fn'](_namespace[var], source_name=var).plot()
        except Exception:
            import traceback; traceback.print_exc()

    def do_ls(self, _):
        """List all available commands."""
        names = [n[3:] for n in dir(self) if n.startswith('do_') and n != 'do_EOF']
        for name in sorted(names):
            doc = (getattr(self, f'do_{name}').__doc__ or '').strip().splitlines()[0]
            print(f'  {_G}{name:<20}{_R} {doc}')

    def do_EOF(self, _):
        print('\nByeeee!')
        return True


if __name__ == '__main__':
    QuantumZoeShell().cmdloop()
