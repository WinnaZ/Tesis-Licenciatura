"""Shared machinery for the two Lorenz-statistics graphers (`avg_lorenz` /
`lorenz_fluctuations`). Each turns a MajorizationStats, a bare RunHistory, or a
list of either into a uniform list of plot views; a bare RunHistory is an
ensemble of one (sd = 0). `_LorenzGrapher` holds the drawing; the two concrete
graphers only pick which series (`avg` or `sd`) and the labels."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from graphs.grapher import Grapher
from models import MajorizationStats, RunHistory
from utils.majorization import lorenz_curve


def to_views(obj) -> tuple[list[SimpleNamespace], bool]:
    items = obj if isinstance(obj, list) else [obj]
    return [_view(o) for o in items], isinstance(obj, list)


def _view(o) -> SimpleNamespace:
    if isinstance(o, MajorizationStats):
        return SimpleNamespace(
            label=o.algo_label or 'ensemble',
            k_grid=o.k_grid,
            avg=o.avg_lorenz,
            sd=o.sd_lorenz,
            gate_counts=list(o.recorded_gate_counts),
            n=o.n_qubits,
        )
    if isinstance(o, RunHistory):
        avg = np.stack([lorenz_curve(s.probabilities) for s in o.states])
        n = o.n_qubits
        N = 2 ** n
        return SimpleNamespace(
            label=f'{o.algorithm_name or "run"} n={n}',
            k_grid=np.arange(N + 1) / N,
            avg=avg,
            sd=np.zeros_like(avg),
            gate_counts=list(range(len(avg))),
            n=n,
        )
    raise TypeError(f'expected MajorizationStats or RunHistory, got {type(o).__name__}')


class _LorenzGrapher(Grapher):
    """Base for avg_lorenz / lorenz_fluctuations. Subclasses set `name`, `_SERIES`
    ('avg' or 'sd'), `_YLABEL` and `_TITLE`."""

    _SERIES = 'avg'
    _YLABEL = ''
    _TITLE = ''

    def __init__(self, result, source_name: str = '', o: str | None = None, step: str = '-1'):
        self._views, self._multi = to_views(result)
        self._step = str(step)
        # Grapher.__init__ sets run_history / _source_prefix / _custom_name; a
        # stub run_history is enough for _filepath (it only reads .n_qubits).
        super().__init__(SimpleNamespace(n_qubits=self._views[0].n), source_name, o)

    def plot(self) -> None:
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(8, 6))
        get = lambda v: getattr(v, self._SERIES)

        if len(self._views) == 1 and self._step == 'all':
            v = self._views[0]
            rows = get(v)
            colors = plt.cm.viridis(np.linspace(0, 1, len(rows)))
            for j, row in enumerate(rows):
                ax.plot(v.k_grid, row, color=colors[j], lw=1.6, label=f'{v.gate_counts[j]} gates')
            ax.legend(fontsize=9, ncol=2)
        else:
            idx = int(self._step)
            for v in self._views:
                ax.plot(v.k_grid, get(v)[idx], lw=2, marker='.', ms=3,
                        label=f'{v.label}  ({v.gate_counts[idx]} gates)')
            ax.legend(fontsize=11)

        ax.set_xlabel('k / N', fontsize=16)
        ax.set_ylabel(self._YLABEL, fontsize=16)
        ax.set_xlim(0, 1)
        ax.set_title(f'{self._TITLE}  ({self._views[0].n} qubits)', fontsize=15)
        ax.tick_params(labelsize=12)
        plt.tight_layout()
        plt.savefig(self._filepath('png'), dpi=150)
        self._show_fullscreen(fig)
