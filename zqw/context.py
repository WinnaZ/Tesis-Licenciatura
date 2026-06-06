import importlib
import inspect
import sys
from pathlib import Path

from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.lexers import Lexer

from graphs.grapher import Grapher
from experiments.experiment import Experiment

_ROOT = Path(__file__).parent


def _load_algorithms() -> dict:
    result = {}
    for path in sorted((_ROOT / 'algorithms').glob('*.py')):
        if path.stem.startswith('_'):
            continue
        mod = importlib.import_module(f'algorithms.{path.stem}')
        for _, cls in inspect.getmembers(mod, inspect.isclass):
            if cls.__module__ == mod.__name__ and hasattr(cls, 'run'):
                result[path.stem.lower()] = {'fn': cls}
                break
    return result

def _load_graphs() -> dict:
    result = {}
    for path in sorted((_ROOT / 'graphs').glob('*.py')):
        if path.stem.startswith('_') or path.stem == 'grapher':
            continue
        mod = importlib.import_module(f'graphs.{path.stem}')
        for _, cls in inspect.getmembers(mod, inspect.isclass):
            if cls.__module__ == mod.__name__ and issubclass(cls, Grapher) and cls is not Grapher:
                result[getattr(cls, 'name', path.stem)] = {'fn': cls}
                break
    return result


def _load_experiments() -> dict:
    result = {}
    for path in sorted((_ROOT / 'experiments').glob('*.py')):
        if path.stem.startswith('_'):
            continue
        mod = importlib.import_module(f'experiments.{path.stem}')
        for _, cls in inspect.getmembers(mod, inspect.isclass):
            if cls.__module__ == mod.__name__ and issubclass(cls, Experiment) and cls is not Experiment:
                result[path.stem.lower()] = {'fn': cls}
                break
    return result


ALGORITHMS  = _load_algorithms()
GRAPHS      = _load_graphs()
EXPERIMENTS = _load_experiments()

from noise import NOISE_CLASSES
from noise.Noise import IdentityNoise

namespace = {name: entry['fn'] for name, entry in GRAPHS.items()}
for entry in ALGORITHMS.values():
    namespace[entry['fn'].__name__] = entry['fn']
for entry in EXPERIMENTS.values():
    namespace[entry['fn'].__name__] = entry['fn']
for cls, _ in NOISE_CLASSES.values():
    namespace[cls.__name__] = cls
namespace['IdentityNoise'] = IdentityNoise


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
    namespace.clear()
    namespace.update({n: e['fn'] for n, e in GRAPHS.items()})
    for e in (*ALGORITHMS.values(), *EXPERIMENTS.values()):
        namespace[e['fn'].__name__] = e['fn']
    for cls, _ in NOISE_CLASSES.values():
        namespace[cls.__name__] = cls
    namespace['IdentityNoise'] = IdentityNoise
    namespace.update(user_vars)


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


class CmdCompleter(Completer):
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
                if cmd_name == 'run':
                    if c in ALGORITHMS:
                        yield Completion(c, start_position=-len(prefix), display=FormattedText([('fg:ansicyan bold', c)]))
                    elif c in EXPERIMENTS:
                        yield Completion(c, start_position=-len(prefix), display=FormattedText([('fg:#9057d4 bold', c)]))
                    else:
                        yield Completion(c, start_position=-len(prefix))
                else:
                    yield Completion(c, start_position=-len(prefix))
