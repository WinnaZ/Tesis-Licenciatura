import importlib
import inspect
from pathlib import Path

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

namespace = {name: entry['fn'] for name, entry in GRAPHS.items()}
for entry in ALGORITHMS.values():
    namespace[entry['fn'].__name__] = entry['fn']
for entry in EXPERIMENTS.values():
    namespace[entry['fn'].__name__] = entry['fn']
