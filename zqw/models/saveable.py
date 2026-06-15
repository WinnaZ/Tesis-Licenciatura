from __future__ import annotations

import pickle
from pathlib import Path

_SAVES_DIR = Path(__file__).parent.parent / '.db'


def _lookup_name(obj) -> tuple[str, dict]:
    from context import namespace  # lazy import — both modules are loaded by call time
    names = [k for k, v in namespace.items() if v is obj and not k.startswith('_')]
    return (names[-1] if names else 'unnamed'), namespace


class Saveable:
    def save(self) -> None:
        name, _ = _lookup_name(self)
        _SAVES_DIR.mkdir(parents=True, exist_ok=True)
        path = _SAVES_DIR / f'{name}.pkl'
        with open(path, 'wb') as f:
            pickle.dump(self, f)
        print(f'Saved → {path}')

    @classmethod
    def load(cls, name: str):
        path = _SAVES_DIR / f'{name}.pkl'
        if not path.exists():
            available = [p.stem for p in _SAVES_DIR.glob('*.pkl')] if _SAVES_DIR.exists() else []
            raise FileNotFoundError(f"'{name}' not found. Available: {available}")
        with open(path, 'rb') as f:
            return pickle.load(f)

    def delete(self) -> None:
        name, ns = _lookup_name(self)
        path = _SAVES_DIR / f'{name}.pkl'
        if path.exists():
            path.unlink()
            print(f'Deleted → {path}')
        ns.pop(name, None)
