import importlib
import inspect
import re
import sys
from pathlib import Path

from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.lexers import Lexer

from graphs.grapher import Grapher
from experiments.experiment import Experiment

_ROOT = Path(__file__).parent


def _load_algorithms() -> dict[str, type]:
    result = {}
    for path in sorted((_ROOT / 'algorithms').glob('*.py')):
        if path.stem.startswith('_'):
            continue
        mod = importlib.import_module(f'algorithms.{path.stem}')
        for _, cls in inspect.getmembers(mod, inspect.isclass):
            if cls.__module__ == mod.__name__ and hasattr(cls, 'run'):
                result[path.stem.lower()] = cls
                break
    return result

def _load_graphs() -> dict[str, type]:
    result = {}
    for path in sorted((_ROOT / 'graphs').glob('*.py')):
        if path.stem.startswith('_') or path.stem == 'grapher':
            continue
        mod = importlib.import_module(f'graphs.{path.stem}')
        for _, cls in inspect.getmembers(mod, inspect.isclass):
            if cls.__module__ == mod.__name__ and issubclass(cls, Grapher) and cls is not Grapher:
                result[getattr(cls, 'name', path.stem)] = cls
                break
    return result


def _load_experiments() -> dict[str, type]:
    result = {}
    for path in sorted((_ROOT / 'experiments').glob('*.py')):
        if path.stem.startswith('_'):
            continue
        mod = importlib.import_module(f'experiments.{path.stem}')
        for _, cls in inspect.getmembers(mod, inspect.isclass):
            if cls.__module__ == mod.__name__ and issubclass(cls, Experiment) and cls is not Experiment:
                result[path.stem.lower()] = cls
                break
    return result


ALGORITHMS  = _load_algorithms()
GRAPHS      = _load_graphs()
EXPERIMENTS = _load_experiments()

from noise import NOISE_CLASSES
from pprint import pprint
import models as _models

def _build_namespace(keep: dict = None):
    namespace.clear()
    namespace.update(GRAPHS)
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
    _skip = {'graphs.grapher', 'experiments.experiment', 'experiments.__init__', 'noise.Noise'}
    for name, mod in list(sys.modules.items()):
        if name.startswith(('algorithms.', 'graphs.', 'experiments.', 'noise.')) and name not in _skip:
            importlib.reload(mod)
    ALGORITHMS.clear();  ALGORITHMS.update(_load_algorithms())
    GRAPHS.clear();      GRAPHS.update(_load_graphs())
    EXPERIMENTS.clear(); EXPERIMENTS.update(_load_experiments())
    from noise import reload_noise_classes; reload_noise_classes()
    user_vars = {k: v for k, v in namespace.items() if k.endswith('_history') or k == '_last_algo'}
    _build_namespace(keep=user_vars)


class CommandLexer(Lexer):
    def lex_document(self, document):
        text = document.text
        def get_line(lineno):
            if not text:
                return [('', '')]
            tokens = []
            first, sep, rest = text.partition(' ')
            if first == 'run':
                tokens.append(('class:cmd-run', first))
                if not sep:
                    return tokens
                name, sep2, tail = rest.partition(' ')
                if name in ALGORITHMS:
                    tokens.append(('', ' '))
                    tokens.append(('class:cmd-algo', name))
                elif name in EXPERIMENTS:
                    tokens.append(('', ' '))
                    tokens.append(('class:cmd-exp', name))
                else:
                    tokens.append(('', ' ' + name))
                if sep2:
                    tokens.append(('', ' ' + tail))
                return tokens
            elif first == 'graph':
                tokens.append(('class:cmd-graph', first))
                if not sep:
                    return tokens
                name, sep2, tail = rest.partition(' ')
                if name in GRAPHS:
                    tokens.append(('', ' '))
                    tokens.append(('class:cmd-graph-name', name))
                else:
                    tokens.append(('', ' ' + name))
                if sep2:
                    tokens.append(('', ' ' + tail))
                return tokens
            return [('', text)]
        return get_line


def _attr_completions(expr: str, ns: dict):
    """Yield (attr_name, start_position) using jedi.Interpreter — same backend as IPython."""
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
                        yield Completion(c, start_position=-len(prefix), display=FormattedText([('fg:ansicyan bold', c)]))
                    elif c in EXPERIMENTS:
                        yield Completion(c, start_position=-len(prefix), display=FormattedText([('fg:#9057d4 bold', c)]))
                    else:
                        yield Completion(c, start_position=-len(prefix))
                else:
                    yield Completion(c, start_position=-len(prefix))
