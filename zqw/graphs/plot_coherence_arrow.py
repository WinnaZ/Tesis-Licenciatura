import numpy as np

from graphs.grapher import Grapher
from graphs.plot_majorization import PlotMajorization, _SnapHandler
from graphs.plot_noise_robustness import _channel_shades
from models.run_history import MultiRunHistory

# a step breaks the coherence arrow when the normalized l1 coherence grows by more than this
_COH_TOL = 1e-12


class PlotCoherenceArrow(Grapher):
    """Normalized l1 coherence of every step against the step k, for some δ of a sweep.

    Given a sweep (MultiRunHistory) and `d`, a comma-separated list of δ, it draws one
    curve per δ and snaps the segment of every step where the coherence grows, that is,
    where the coherence arrow breaks, the same way PlotMajorization snaps the steps
    where the majorization arrow breaks. `names` relabels the curves and `title`
    replaces the title.
    """
    name = 'coherence_arrow'

    def __init__(self, result, source_name: str = '', o: str | None = None,
                 d: str = '', names: str = '', title: str = '', palette: str = 'viridis'):
        if not isinstance(result, MultiRunHistory) or not str(d):
            raise ValueError('coherence_arrow needs a sweep and d=δ1,δ2,...')
        deltas = np.asarray(result.delta_values, dtype=float)
        picked = [int(np.argmin(np.abs(deltas - float(x)))) for x in str(d).split(',')]
        runs = [result.runs[i] for i in picked]
        super().__init__(runs[0], source_name, o)
        self._curves = [[float(s.l1_coherence) for s in run.states] for run in runs]
        self._labels = names.split(',') if names else [rf'$\delta = {deltas[i]:g}$' for i in picked]
        if len(self._labels) != len(runs):
            raise ValueError(f'names has {len(self._labels)} labels for {len(runs)} curves')
        self._title = title
        # 'channel' draws δ = 0 in black and the rest in shades of the channel color
        if palette not in ('viridis', 'channel'):
            raise ValueError(f"palette must be viridis or channel, got {palette!r}")
        self._colors = _channel_shades(result.noise_type, [deltas[i] for i in picked]) if palette == 'channel' else None
        # the QFT sweeps are per step, not per iteration
        self._xlabel = 'Step k' if getattr(result, 'rate_label', '') == 'per-step' else 'Iteration k'

    def plot(self) -> None:
        import matplotlib.pyplot as plt
        from matplotlib.lines import Line2D

        K = len(self._curves[0])
        steps = list(range(K))
        colors = self._colors or plt.cm.viridis(np.linspace(0, 0.85, len(self._curves)))

        fig, ax = plt.subplots(figsize=(8, 5))
        snaps = []   # (c, k, color) of the segments drawn snapped once the layout is final
        for c, label, color in zip(self._curves, self._labels, colors):
            ax.plot([], [], color=color, linewidth=2, marker='o', markersize=6, label=label)
            ax.plot(steps, c, color=color, linestyle='none', marker='o', markersize=6)
            for k in range(1, K):
                if c[k] > c[k - 1] + _COH_TOL:
                    snaps.append((c, k, color))
                else:
                    ax.plot([k - 1, k], [c[k - 1], c[k]], color=color, linewidth=2)

        ax.set_xlabel(self._xlabel, fontsize=16)
        ax.set_ylabel(r'$\widetilde{C}_{\ell_1}(\rho_k)$ (normalized coherence)', fontsize=16)
        if self._title != 'none':   # 'none' leaves the plot without a title, when the caption already says it
            ax.set_title(self._title or f'Coherence, {self._algo_name} ({self.run_history.n_qubits} qubits)',
                         fontsize=15)
        ax.set_ylim(0, 1.05)
        ax.set_xlim(-0.3, K - 0.7)
        ax.set_xticks(steps)
        ax.tick_params(labelsize=13)
        handles, names = ax.get_legend_handles_labels()
        handler_map = {}
        if snaps:
            key = Line2D([], [], color='gray', linewidth=2)
            handler_map[key] = _SnapHandler()
            handles.append(key)
            names.append(r'$\widetilde{C}_{\ell_1}(\rho_k) > \widetilde{C}_{\ell_1}(\rho_{k-1})$')
        ax.legend(handles, names, handler_map=handler_map, fontsize=11)

        plt.tight_layout()
        for c, k, color in snaps:
            PlotMajorization._snapped(fig, ax, (k - 1, c[k - 1]), (k, c[k]), color)
        plt.savefig(self._filepath('png'), dpi=150)
        self._show_fullscreen(fig)
