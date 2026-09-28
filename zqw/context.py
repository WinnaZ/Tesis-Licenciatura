import importlib
import inspect
import re
import sys
from pathlib import Path

from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.lexers import Lexer

from algorithms.Algorithm import Algorithm
from graphs.grapher import Grapher
from experiments.experiment import Experiment

_ROOT = Path(__file__).parent

from models.db import DIR as SAVES_DIR   # una sola definicion, en models/db


import pkgutil

def _load(subdir: str, base: type = None) -> dict[str, type]:
    # Baja por los subpaquetes, que es lo que permite agrupar los algoritmos en
    # Quantum y Classical sin que el shell tenga que enterarse de la division.
    result = {}
    for info in pkgutil.iter_modules([str(_ROOT / subdir.replace('.', '/'))]):
        if info.ispkg:
            result.update(_load(f'{subdir}.{info.name}', base))
            continue
        mod = importlib.import_module(f'{subdir}.{info.name}')
        for _, cls in inspect.getmembers(mod, inspect.isclass):
            if cls.__module__ == mod.__name__:
                if base is None or (issubclass(cls, base) and cls is not base and 'name' in cls.__dict__):
                    result[cls.name] = cls
                    break
    return result


ALGORITHMS  = _load('algorithms', Algorithm)
GRAPHS      = _load('graphs',      Grapher)
EXPERIMENTS = _load('experiments', Experiment)

from noise import NOISE_CLASSES
from pprint import pprint
import models as _models

def _build_namespace(keep: dict = None):
    namespace.clear()
    namespace.update(GRAPHS)
    namespace.update(ALGORITHMS)
    namespace.update(EXPERIMENTS)
    for cls in (*ALGORITHMS.values(), *EXPERIMENTS.values(), *NOISE_CLASSES.values()):
        namespace[cls.__name__] = cls
    for _name in _models.__all__:
        namespace[_name] = getattr(_models, _name)
    namespace['pprint'] = pprint
    if keep:
        namespace.update(keep)

namespace = {}
_build_namespace()


def reload_context():
    # Base classes must NOT be reloaded: _load()'s issubclass() checks compare
    # against the references imported at the top of this module, so reloading a
    # base (new class object) would make every subclass fail the check.
    _skip = {'algorithms.Algorithm', 'graphs.grapher', 'graphs._lorenz_common',
             'experiments.experiment', 'experiments.__init__', 'noise.Noise'}
    for name, mod in list(sys.modules.items()):
        if name.startswith(('algorithms.', 'graphs.', 'experiments.', 'noise.')) and name not in _skip:
            importlib.reload(mod)
    ALGORITHMS.clear();  ALGORITHMS.update(_load('algorithms', Algorithm))
    GRAPHS.clear();      GRAPHS.update(_load('graphs',      Grapher))
    EXPERIMENTS.clear(); EXPERIMENTS.update(_load('experiments', Experiment))
    from noise import reload_noise_classes; reload_noise_classes()
    user_vars = {k: v for k, v in namespace.items() if k.endswith('_history') or k == '_last_algo'}
    _build_namespace(keep=user_vars)


def _algo_style(name: str) -> str:
    # Los clasicos van en una version apagada del cyan de los cuanticos.
    if '.Classical.' in ALGORITHMS[name].__module__:
        return 'class:cmd-algo-classical'
    return 'class:cmd-algo'


class CommandLexer(Lexer):
    def __init__(self, shell):
        self._commands = {n[3:] for n in dir(shell) if n.startswith('do_')}

    def lex_document(self, document):
        text = document.text
        def get_line(lineno):
            if not text:
                return [('', '')]
            first, sep, rest = text.partition(' ')
            if first not in self._commands:
                return [('', text)]
            tokens = [('class:cmd', first)]
            if not sep:
                return tokens
            if first != 'run':
                tokens.append(('', ' ' + rest))
                return tokens
            name, sep2, tail = rest.partition(' ')
            if name in ALGORITHMS:
                tokens.append(('', ' '))
                tokens.append((_algo_style(name), name))
            elif name in EXPERIMENTS:
                tokens.append(('', ' '))
                tokens.append(('class:cmd-exp', name))
            elif name in GRAPHS:
                tokens.append(('', ' '))
                tokens.append(('class:cmd-graph-name', name))
            else:
                tokens.append(('', ' ' + name))
            if sep2:
                tokens.append(('', ' ' + tail))
            return tokens
        return get_line


def _attr_completions(expr: str, ns: dict):
    """Yield (attr_name, start_position) using jedi.Interpreter, same backend as IPython."""
    if '=' in expr:
        _, _, expr = expr.partition('=')
    attr_prefix = expr.rsplit('.', 1)[-1] if '.' in expr else expr
    try:
        import jedi
        script = jedi.Interpreter(expr, namespaces=[ns])
        for c in script.complete(1, len(expr)):
            if c.name.startswith('__') and not attr_prefix.startswith('_'):
                continue
            yield c.name, -(len(c.name) - len(c.complete))
    except Exception:
        # dir() fallback if jedi fails
        obj_expr, _, pfx = expr.rpartition('.')
        try:
            obj = eval(obj_expr, ns)
            for attr in sorted(dir(obj)):
                if not attr.startswith(pfx):
                    continue
                if attr.startswith('__') and not pfx.startswith('_'):
                    continue
                yield attr, -len(pfx)
        except Exception:
            pass


class CmdCompleter(Completer):
    def __init__(self, shell):
        self.shell = shell

    def get_completions(self, document, complete_event):
        text = document.text_before_cursor
        words = text.split()
        at_new_word = text.endswith(' ')

        if not words or (not at_new_word and len(words) == 1):
            prefix = words[0] if words else ''
            # extract last identifier/attribute chain (handles `dir(RunH`, `isinstance(x, Dep`, etc.)
            m = re.search(r'[a-zA-Z_][a-zA-Z0-9_.]*$', prefix)
            fragment = m.group() if m else prefix
            if '.' in fragment:
                for attr, sp in _attr_completions(fragment, namespace):
                    yield Completion(attr, start_position=sp)
                return
            for c in self.shell.completenames(fragment, text, 0, len(fragment)):
                yield Completion(c, start_position=-len(fragment))
        else:
            cmd_name = words[0]
            prefix = '' if at_new_word else words[-1]
            begidx = len(text) - len(prefix)
            if '.' in prefix:
                for attr, sp in _attr_completions(prefix, namespace):
                    yield Completion(attr, start_position=sp)
                return
            fn = getattr(self.shell, f'complete_{cmd_name}', self.shell.completedefault)
            for c in fn(prefix, text, begidx, len(text)):
                if cmd_name == 'run':
                    if c in ALGORITHMS:
                        yield Completion(c, start_position=-len(prefix), display=FormattedText([(_algo_style(c), c)]))
                    elif c in EXPERIMENTS:
                        yield Completion(c, start_position=-len(prefix), display=FormattedText([('fg:#9057d4 bold', c)]))
                    elif c in GRAPHS:
                        yield Completion(c, start_position=-len(prefix), display=FormattedText([('fg:#d966cc bold', c)]))
                    else:
                        yield Completion(c, start_position=-len(prefix))
                else:
                    yield Completion(c, start_position=-len(prefix))
