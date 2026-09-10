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
            label=getattr(o, 'label', '') or o.algo_label or 'ensemble',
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
            label=o.algorithm_name or 'run',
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

        fig, ax = plt.subplots(figsize=(14, 9))
        get = lambda v: getattr(v, self._SERIES)
        fs = lambda base: self._fs(fig, base)

        if len(self._views) == 1 and self._step == 'all':
            v = self._views[0]
            rows = get(v)
            colors = plt.cm.viridis(np.linspace(0, 1, len(rows)))
            for j, row in enumerate(rows):
                ax.plot(v.k_grid, row, color=colors[j], lw=1.6, label=f'{v.gate_counts[j]} gates')
            legend = ax.legend(fontsize=fs(14), ncol=2, loc='lower right')
            gates_note = 'every depth'
        else:
            idx = int(self._step)
            for v in self._views:
                ax.plot(v.k_grid, get(v)[idx], lw=2.5, marker='.', ms=5, label=v.label)
            legend = ax.legend(fontsize=fs(22), loc='upper right')
            gates_note = f'{self._views[0].gate_counts[idx]} gates'

        xlabel = ax.set_xlabel('k / N', fontsize=fs(26))
        ylabel = ax.set_ylabel(self._YLABEL, fontsize=fs(26))
        title = ax.set_title(f'{self._TITLE}  ({self._views[0].n} qubits, {gates_note})', fontsize=fs(30))
        ax.set_xlim(0, 1)
        ax.tick_params(labelsize=fs(22))

        plt.tight_layout()
        plt.savefig(self._filepath('png'), dpi=150, bbox_inches='tight')
        self._install_responsive_fonts(fig, [
            (title, 30), (xlabel, 26), (ylabel, 26),
            (ax.get_xticklabels() + ax.get_yticklabels(), 22),
            (legend.get_texts(), 22 if self._step != 'all' else 14),
        ])
        self._show_fullscreen(fig)
