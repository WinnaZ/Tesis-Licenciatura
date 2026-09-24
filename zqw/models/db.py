"""
El .db, que es donde zqw guarda y levanta variables entre sesiones.

Todo lo que sabe donde viven los pickles y en que formato estan vive aca. El
shell solo parsea comandos y los modelos solo modelan.

Formato. Un archivo son dos objetos pickle consecutivos, el liviano primero y
el completo despues. Cada llamada a pickle.dump queda autocontenida, asi que
la parte liviana se puede leer sola sin tocar los gigabytes de matrices que
vienen atras. Un barrido de n=7 con matrices son 4.8 GB en disco pero 400 KB
al levantarlo. Cuando el objeto no tiene matrices que sacar se escribe una
sola parte, y los archivos viejos de una sola parte se leen igual.
"""

from __future__ import annotations

import copy
import pickle
from pathlib import Path

DIR = Path(__file__).parent.parent / '.db'


def path(name: str) -> Path:
    return DIR / f'{name}.pkl'


def names() -> list[str]:
    """Lo que hay guardado, ordenado."""
    return sorted(p.stem for p in DIR.glob('*.pkl')) if DIR.exists() else []


def write(name: str, obj) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    liviano = lightened(obj)
    with open(path(name), 'wb') as f:
        pickle.dump(liviano, f)
        if liviano is not obj:
            pickle.dump(obj, f)


def read(name: str, full: bool = False):
    """La parte liviana, o la completa si la hay y se pide."""
    with open(path(name), 'rb') as f:
        primero = pickle.load(f)
        if not full:
            return primero
        try:
            return pickle.load(f)
        except EOFError:
            return primero          # archivo de una sola parte


def delete(name: str) -> bool:
    p = path(name)
    if not p.exists():
        return False
    p.unlink()
    return True


def lightened(obj):
    """Copia sin matrices densidad, o el mismo objeto si no hay ninguna."""
    from models.run_history import MultiRunHistory, _lighten
    if not isinstance(obj, MultiRunHistory):
        return obj
    estados = (s for r in obj.runs
               for s in (r.initial_state, *(x.final_state for x in r.steps)))
    if not any(getattr(s, 'density_matrix', None) is not None for s in estados):
        return obj
    liviano = copy.copy(obj)
    liviano.runs = [_lighten(r) for r in obj.runs]
    liviano._derived_cache = {}
    return liviano
