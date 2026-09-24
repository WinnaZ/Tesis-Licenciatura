from __future__ import annotations

from models import db


def _lookup_name(obj) -> tuple[str, dict]:
    from context import namespace  # lazy import, both modules are loaded by call time
    names = [k for k, v in namespace.items() if v is obj and not k.startswith('_')]
    return (names[-1] if names else 'unnamed'), namespace


class Saveable:
    @classmethod
    def load(cls, name: str, full: bool = False):
        if name not in db.names():
            raise FileNotFoundError(f"'{name}' not found. Available: {db.names()}")
        return db.read(name, full=full)

    def delete(self) -> None:
        name, ns = _lookup_name(self)
        if db.delete(name):
            print(f'Deleted → {db.path(name)}')
        ns.pop(name, None)
