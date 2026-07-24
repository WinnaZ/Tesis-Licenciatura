import os

import numpy as np

from graphs.grapher import Grapher
from models.run_history import MultiRunHistory

_FILES_DIR = os.path.join(os.path.dirname(__file__), 'results')
_COLORS = ['teal', 'darkorange', 'forestgreen', 'magenta', 'mediumpurple', 'saddlebrown']


class PlotNoiseRobustness(Grapher):
    name = 'noise_robustness'

    _BASE_HEIGHT = 9  # figure height (inches) the reference font sizes below were tuned against

    def __init__(self, result: MultiRunHistory | list[MultiRunHistory], source_name: str = '', o: str | None = None,
                 show_info: bool = True):
        self._results = result if isinstance(result, list) else [result]
        self._multi = isinstance(result, list)
        self._custom_name = o
        self._show_info = show_info

    def plot(self) -> None:
        if self._multi:
            self._plot_multi()
        else:
            self._plot_single()

    def _fs(self, fig, base: float) -> float:
        """Scale a reference font size (tuned at _BASE_HEIGHT inches) to the actual figure height."""
        return base * fig.get_size_inches()[1] / self._BASE_HEIGHT

    def _plot_single(self) -> None:
        import matplotlib.pyplot as plt

        r = self._results[0]
        deltas = np.array(r.delta_values)
        pmaxs  = np.array(r.pmax_values)

        fig, ax = plt.subplots(figsize=(14, 9))

        ax.plot(deltas, pmaxs, color='teal', linewidth=3,
                label=r'$p_{\max}(\delta)$')

        ax.axhline(r.p_min, color='red', linewidth=2, linestyle='--',
                   label=rf'$p_{{\min}}={r.p_min:.3f}$')

        if r.delta_maj is not None:
            ax.axvline(r.delta_maj, color='gray', linewidth=2, linestyle=':',
                       label=rf'$\delta_{{\rm maj}}\approx{r.delta_maj:.3f}$')

        if r.delta_adv is not None:
            ax.axvline(r.delta_adv, color='red', linewidth=2, linestyle=':',
                       label=rf'$\delta_{{\rm adv}}\approx{r.delta_adv:.3f}$')

        if r.delta_maj is not None and r.delta_adv is not None:
            ax.axvspan(r.delta_maj, r.delta_adv, alpha=0.15, color='gray')

        noise_label = r.noise_type.replace('_', ' ')
        ax.set_title(f'Grover ($n={r.n}$) with {noise_label} noise', fontsize=self._fs(fig, 34))
        ax.set_xlabel(r'per-iteration error rate $\delta$', fontsize=self._fs(fig, 28))
        ax.set_ylabel('maximum success probability', fontsize=self._fs(fig, 28))
        ax.tick_params(labelsize=self._fs(fig, 30))
        ax.set_xlim(r.delta_values[0], r.delta_values[-1])
        ax.set_ylim(0, 1.05)
        ax.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
        if self._show_info:
            ax.legend(fontsize=self._fs(fig, 26), loc='upper right')
        plt.tight_layout()

        os.makedirs(_FILES_DIR, exist_ok=True)
        fname = self._custom_name if self._custom_name else f'{r.n}q_{r.noise_type}_noise_robustness'
        path = os.path.join(_FILES_DIR, f'{fname}.png')
        plt.savefig(path, dpi=150, bbox_inches='tight')
        self._show_fullscreen(fig)

    def _plot_multi(self) -> None:
        import matplotlib.pyplot as plt
        from matplotlib.lines import Line2D

        fig, ax = plt.subplots(figsize=(14, 9))

        for i, r in enumerate(self._results):
            color = _COLORS[i % len(_COLORS)]
            deltas = np.array(r.delta_values)
            pmaxs = np.array(r.pmax_values)
            noise_label = r.noise_type.replace('_', ' ')

            maj_str = rf'$\delta_{{\rm maj}}={r.delta_maj:.3f}$' if r.delta_maj is not None else rf'$\delta_{{\rm maj}}=\varnothing$'
            adv_str = rf'$\delta_{{\rm adv}}={r.delta_adv:.3f}$' if r.delta_adv is not None else rf'$\delta_{{\rm adv}}=\varnothing$'
            ax.plot(deltas, pmaxs, color=color, linewidth=3,
                    label=rf'$p_{{\max}}$ {noise_label} ({maj_str}, {adv_str})')

            if r.delta_maj is not None:
                ax.axvline(r.delta_maj, color=color, linewidth=1.5, linestyle=':')

            if r.delta_adv is not None:
                ax.axvline(r.delta_adv, color=color, linewidth=1.5, linestyle='--')

        seen_pmins = set()
        for r in self._results:
            if r.p_min not in seen_pmins:
                ax.axhline(r.p_min, color='red', linewidth=2, linestyle='--',
                           label=rf'$p_{{\min}}={r.p_min:.3f}$')
                seen_pmins.add(r.p_min)

        if self._show_info:
            proxy = [
                Line2D([0], [0], color='gray', linewidth=1.5, linestyle=':', label=r'$\delta_{\rm maj}$'),
                Line2D([0], [0], color='gray', linewidth=1.5, linestyle='--', label=r'$\delta_{\rm adv}$'),
            ]
            handles, labels = ax.get_legend_handles_labels()
            ax.legend(handles + proxy, labels + [h.get_label() for h in proxy],
                      fontsize=self._fs(fig, 22), loc='upper right')

        n_vals = sorted({r.n for r in self._results})
        n_str = ', '.join(str(n) for n in n_vals)
        ax.set_title(f'Grover ($n={n_str}$) noise robustness comparison', fontsize=self._fs(fig, 34))
        ax.set_xlabel(r'per-iteration error rate $\delta$', fontsize=self._fs(fig, 28))
        ax.set_ylabel('maximum success probability', fontsize=self._fs(fig, 28))
        ax.tick_params(labelsize=self._fs(fig, 30))
        ax.set_ylim(0, 1.05)
        ax.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
        plt.tight_layout()

        os.makedirs(_FILES_DIR, exist_ok=True)
        fname = self._custom_name if self._custom_name else 'multi_noise_robustness'
        path = os.path.join(_FILES_DIR, f'{fname}.png')
        plt.savefig(path, dpi=150, bbox_inches='tight')
        self._show_fullscreen(fig)
