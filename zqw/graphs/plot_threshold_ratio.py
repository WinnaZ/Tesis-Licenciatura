import os

import numpy as np

from graphs.grapher import Grapher
from graphs.plot_noise_robustness import _NOISE_NAMES, _noise_color
from models.run_history import MultiRunHistory

_FILES_DIR = os.path.join(os.path.dirname(__file__), 'results')
_LOC_ALIASES = {
    'top-left': 'upper left',
    'top-right': 'upper right',
    'bottom-right': 'lower right',
}


def _step(r: MultiRunHistory) -> float:
    d = np.asarray(r.delta_values, dtype=float)
    return float(np.min(np.diff(d))) if len(d) > 1 else float('inf')


def _finest(sweeps: list[MultiRunHistory], attr: str) -> float | None:
    """The threshold from the finest sweep that resolves it.

    A coarse sweep can only overestimate a threshold, and a narrow one may not
    reach it, so among the sweeps of the same case the finest that finds it wins.
    """
    found = [r for r in sweeps if getattr(r, attr) is not None]
    return getattr(min(found, key=_step), attr) if found else None


class PlotThresholdRatio(Grapher):
    """δ_adv / δ_maj against n, one line per noise channel.

    Above 1 the majorization arrow breaks before the quantum advantage is lost.
    Several sweeps of the same (n, channel) can be passed together, each threshold
    is then read from the finest one that resolves it.
    """
    name = 'threshold_ratio'

    def __init__(self, result: list[MultiRunHistory], source_name: str = '', o: str | None = None,
                 p: str = 'top-left', title: str = ''):
        self._results = result if isinstance(result, list) else [result]
        self._custom_name = o
        if p not in _LOC_ALIASES:
            raise ValueError(f'p must be one of {sorted(_LOC_ALIASES)}, got {p!r}')
        self._loc = _LOC_ALIASES[p]
        # 'none' leaves the plot without a title, when the caption already says it
        self._title = title

    def _ratios(self) -> dict[str, dict[int, float]]:
        cases: dict[tuple[str, int], list[MultiRunHistory]] = {}
        for r in self._results:
            cases.setdefault((r.noise_type, r.n), []).append(r)
        ratios: dict[str, dict[int, float]] = {}
        for (noise, n), sweeps in cases.items():
            maj, adv = _finest(sweeps, 'delta_maj'), _finest(sweeps, 'delta_adv')
            # no advantage even without noise (δ_adv = 0) leaves nothing to compare
            if maj and adv:
                ratios.setdefault(noise, {})[n] = adv / maj
        return ratios

    def plot(self) -> None:
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(14, 9))

        # the channels in the order and with the names the thesis uses
        orden = {k: i for i, k in enumerate(_NOISE_NAMES)}
        for i, (noise, by_n) in enumerate(sorted(self._ratios().items(), key=lambda kv: (orden.get(kv[0], len(orden)), kv[0]))):
            ns = sorted(by_n)
            ax.plot(ns, [by_n[n] for n in ns], color=_noise_color(noise, i), linewidth=3,
                    marker='o', markersize=9, label=_NOISE_NAMES.get(noise, noise.replace('_', ' ')))

        ax.axhline(1, color='gray', linewidth=2, linestyle='--', label=r'$\delta_{\rm adv}=\delta_{\rm maj}$')

        rate = self._results[0].rate_label
        title = None if self._title == 'none' else ax.set_title(
            self._title or f'Grover threshold ratio, {rate} noise', fontsize=self._fs(fig, 34))
        xlabel = ax.set_xlabel('number of qubits $n$', fontsize=self._fs(fig, 28))
        ylabel = ax.set_ylabel(r'$\delta_{\rm adv}\,/\,\delta_{\rm maj}$', fontsize=self._fs(fig, 28))
        ax.tick_params(labelsize=self._fs(fig, 30))
        ns = sorted({r.n for r in self._results})
        ax.set_xticks(ns)
        ax.set_ylim(bottom=0)
        legend = ax.legend(fontsize=self._fs(fig, 22), loc=self._loc)
        plt.tight_layout()

        self._install_responsive_fonts(fig, ([(title, 34)] if title is not None else []) + [
            (xlabel, 28),
            (ylabel, 28),
            (ax.get_xticklabels() + ax.get_yticklabels(), 30),
            (legend.get_texts(), 22),
        ])

        os.makedirs(_FILES_DIR, exist_ok=True)
        fname = self._custom_name if self._custom_name else 'threshold_ratio'
        path = os.path.join(_FILES_DIR, f'{fname}.png')
        plt.savefig(path, dpi=150, bbox_inches='tight')
        self._show_fullscreen(fig)
