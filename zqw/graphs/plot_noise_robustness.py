import os

import numpy as np

from graphs.grapher import Grapher
from models.run_history import MultiRunHistory

_FILES_DIR = os.path.join(os.path.dirname(__file__), 'results')


class PlotNoiseRobustness(Grapher):
    name = 'noise_robustness'

    def __init__(self, result: MultiRunHistory, source_name: str = '', o: str | None = None):
        self.result = result
        self._custom_name = o

    def plot(self) -> None:
        import matplotlib.pyplot as plt

        r = self.result
        deltas = np.array(r.delta_values)
        pmaxs  = np.array(r.pmax_values)

        fig, ax = plt.subplots(figsize=(14, 9))

        # pmax curve: solid before δ_maj, dashed after (arrow broken)
        ax.plot(deltas, pmaxs, color='steelblue', linewidth=3,
                label=r'$p_{\max}(\delta)$')

        # p_min horizontal line — red dashed
        ax.axhline(r.p_min, color='red', linewidth=2, linestyle='--',
                   label=rf'$p_{{\min}}={r.p_min:.3f}$')

        # δ_maj — gray dotted vertical
        if r.delta_maj is not None:
            ax.axvline(r.delta_maj, color='gray', linewidth=2, linestyle=':',
                       label=rf'$\delta_{{\rm maj}}\approx{r.delta_maj:.4f}$')

        # δ_adv — red dotted vertical
        if r.delta_adv is not None:
            ax.axvline(r.delta_adv, color='red', linewidth=2, linestyle=':',
                       label=rf'$\delta_{{\rm adv}}\approx{r.delta_adv:.4f}$')

        # shaded region — light gray
        if r.delta_maj is not None and r.delta_adv is not None:
            ax.axvspan(r.delta_maj, r.delta_adv, alpha=0.15, color='gray')

        noise_label = r.noise_type.replace('_', ' ')
        ax.set_title(f'Grover ($n={r.n}$) with {noise_label} noise', fontsize=34)
        ax.set_xlabel(r'per-iteration error rate $\delta$', fontsize=28)
        ax.set_ylabel('maximum success probability', fontsize=28)
        ax.tick_params(labelsize=30)
        ax.set_xlim(r.delta_values[0], r.delta_values[-1])
        ax.set_ylim(0, 1.05)
        ax.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
        ax.legend(fontsize=26, loc='upper right')
        plt.tight_layout()

        os.makedirs(_FILES_DIR, exist_ok=True)
        fname = self._custom_name if self._custom_name else f'{r.n}q_{r.noise_type}_noise_robustness'
        path = os.path.join(_FILES_DIR, f'{fname}.png')
        plt.savefig(path, dpi=150, bbox_inches='tight')
        self._show_fullscreen(fig)
