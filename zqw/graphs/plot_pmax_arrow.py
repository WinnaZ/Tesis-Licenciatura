import numpy as np

from graphs.grapher import Grapher
from graphs.plot_majorization import PlotMajorization, _SnapHandler
from graphs.plot_noise_robustness import _channel_shades
from models.run_history import ARROW_TOL, MultiRunHistory


class PlotPmaxArrow(Grapher):
    """Success probability of every step against the step k, for some δ of a sweep.

    The success probability is the sweep's own: the marked elements if it has them
    (Grover), the most likely element if not (the QFT), the same as the robustness
    plots. Given `d`, a comma-separated list of δ, it draws one curve per δ and
    snaps the segment of every step where the majorization arrow breaks
    (M(k) < -ARROW_TOL), like PlotMajorization does. `names` relabels the curves
    and `title` replaces the title.
    """
    name = 'pmax_arrow'

    def __init__(self, result, source_name: str = '', o: str | None = None,
                 d: str = '', names: str = '', title: str = '', palette: str = 'viridis'):
        if not isinstance(result, MultiRunHistory) or not str(d):
            raise ValueError('pmax_arrow needs a sweep and d=δ1,δ2,...')
        deltas = np.asarray(result.delta_values, dtype=float)
        picked = [int(np.argmin(np.abs(deltas - float(x)))) for x in str(d).split(',')]
        runs = [result.runs[i] for i in picked]
        super().__init__(runs[0], source_name, o)
        idx = result.marked_indices
        self._marked = bool(idx)
        self._curves = [[float(sum(p[i] for i in idx)) if idx else float(p.max()) for p in result.probs_of(r)]
                        for r in runs]
        self._broken = [[k + 1 for k, m in enumerate(result.m_values_of(r)) if m < -ARROW_TOL] for r in runs]
        self._labels = names.split(',') if names else [rf'$\delta = {deltas[i]:g}$' for i in picked]
        if len(self._labels) != len(runs):
            raise ValueError(f'names has {len(self._labels)} labels for {len(runs)} curves')
        self._title = title
        # 'channel' draws δ = 0 in black and the rest in shades of the channel color
        if palette not in ('viridis', 'channel'):
            raise ValueError(f"palette must be viridis or channel, got {palette!r}")
        self._colors = _channel_shades(result.noise_type, [deltas[i] for i in picked]) if palette == 'channel' else None
        self._xlabel = 'Step k' if getattr(result, 'rate_label', '') == 'per-step' else 'Iteration k'

    def plot(self) -> None:
        import matplotlib.pyplot as plt
        from matplotlib.lines import Line2D

        K = len(self._curves[0])
        steps = list(range(K))
        colors = self._colors or plt.cm.viridis(np.linspace(0, 0.85, len(self._curves)))

        fig, ax = plt.subplots(figsize=(8, 5))
        snaps = []   # (p, k, color) of the segments drawn snapped once the layout is final
        for p, broken, label, color in zip(self._curves, self._broken, self._labels, colors):
            ax.plot([], [], color=color, linewidth=2, marker='o', markersize=6, label=label)
            ax.plot(steps, p, color=color, linestyle='none', marker='o', markersize=6)
            for k in range(1, K):
                if k in broken:
                    snaps.append((p, k, color))
                else:
                    ax.plot([k - 1, k], [p[k - 1], p[k]], color=color, linewidth=2)

        ax.set_xlabel(self._xlabel, fontsize=16)
        # with marked elements it is the success probability; without them (the QFT) it is the
        # most likely element of each step, which only is the answer at the end and without much noise
        what = 'success probability' if self._marked else 'most likely element'
        ax.set_ylabel(rf'$p_{{\max}}$ ({what})', fontsize=16)
        if self._title != 'none':   # 'none' leaves the plot without a title, when the caption already says it
            ax.set_title(self._title or f'{what.capitalize()}, {self._algo_name} ({self.run_history.n_qubits} qubits)',
                         fontsize=15)
        # the QFT tops out at 4/π², so the axis follows the data instead of going to 1
        ax.set_ylim(0, 1.12 * max(max(c) for c in self._curves))
        ax.set_xlim(-0.3, K - 0.7)
        ax.set_xticks(steps)
        ax.tick_params(labelsize=13)
        handles, names = ax.get_legend_handles_labels()
        handler_map = {}
        if snaps:
            key = Line2D([], [], color='gray', linewidth=2)
            handler_map[key] = _SnapHandler()
            handles.append(key)
            names.append(r'$p^{k-1} \, \nprec \, p^{k}$')
        ax.legend(handles, names, handler_map=handler_map, fontsize=11)

        plt.tight_layout()
        for p, k, color in snaps:
            PlotMajorization._snapped(fig, ax, (k - 1, p[k - 1]), (k, p[k]), color)
        plt.savefig(self._filepath('png'), dpi=150)
        self._show_fullscreen(fig)
