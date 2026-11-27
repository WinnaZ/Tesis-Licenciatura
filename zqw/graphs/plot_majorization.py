import numpy as np

from graphs.grapher import Grapher
from models.run_history import ARROW_TOL, MultiRunHistory
from utils.majorization import majorization_persistence


class _SnapHandler:
    """Legend glyph of a broken step: a short segment cut in the middle like the
    snapped segments of the overlay."""

    def legend_artist(self, legend, orig_handle, fontsize, handlebox):
        from matplotlib.lines import Line2D
        x0, y0 = handlebox.xdescent, handlebox.ydescent
        w, h = handlebox.width, handlebox.height
        y, m = h / 2 - y0, w / 2 - x0
        far, near, up = 0.16 * w, 0.07 * w, 0.42 * h
        pieces = [Line2D([-x0, m - far, m - near], [y, y, y + up]),
                  Line2D([m + near, m + far, w - x0], [y - up, y, y])]
        for piece in pieces:
            piece.set_color(orig_handle.get_color())
            piece.set_linewidth(2)
            piece.set_solid_capstyle('round')
            piece.set_transform(handlebox.get_transform())
            handlebox.add_artist(piece)
        return pieces[0]


class PlotMajorization(Grapher):
    name = 'majorization'
    """
    Recreates Fig. 1(b) of the majorization paper: success probability p_k and
    relative entropy of coherence Cr(ρ_k) vs iteration step k, for any experiment
    RunHistory.

    Also annotates the first step where the majorization arrow breaks (M(k) < 0).

    Given a sweep (MultiRunHistory) and `d`, a comma-separated list of δ, or a
    list of runs, it overlays instead the success probability p_k of each one
    against k, draws the segment of every step where its arrow breaks
    (M(k) < -ARROW_TOL) snapped, like the broken arrows of the thesis tables,
    and, for Grover, draws a line at k_opt. `mark` changes how a broken step is
    drawn. `names` relabels the curves (for
    instance to write δ in another convention) and `title` replaces the title.
    """

    # how a broken step is drawn in the overlay: a circle on the point k, the
    # snapped arrow of the thesis tables on the segment from k-1 to k, or the
    # sign of the definition, p^{k-1} not majorized by p^k, over that segment
    _MARKS = ('circle', 'snap', 'nprec')

    def __init__(self, result, source_name: str = '', o: str | None = None,
                 d: str = '', names: str = '', title: str = '', mark: str = 'snap',
                 palette: str = 'viridis'):
        if mark not in self._MARKS:
            raise ValueError(f"mark must be one of {', '.join(self._MARKS)}, got {mark!r}")
        self._overlay = None
        self._title = title
        self._mark = mark
        if isinstance(result, MultiRunHistory) and str(d):
            deltas = np.asarray(result.delta_values, dtype=float)
            runs = [result.runs[int(np.argmin(np.abs(deltas - float(x))))] for x in str(d).split(',')]
            probs = [[np.asarray(p, dtype=float) for p in result.probs_of(r)] for r in runs]
            targets = list(result.marked_indices) if result.marked_indices else None
        elif isinstance(result, (list, tuple)):
            runs = list(result)
            probs = [[np.asarray(s.probabilities, dtype=float) for s in r.states] for r in runs]
            targets = None
        else:
            runs = None
        if runs is None:
            super().__init__(result, source_name, o)
            return
        super().__init__(runs[0], source_name, o)
        if targets is None:
            # the same rule as Grapher._target_indices, on the first run's last step
            final = probs[0][-1]
            threshold = max(2.0 / len(final), final.mean() + final.std())
            targets = list(np.where(final > threshold)[0]) or [int(np.argmax(final))]
        labels = names.split(',') if names else [rf'$\delta = {float(getattr(r, "noise_delta", 0.0)):g}$' for r in runs]
        if len(labels) != len(runs):
            raise ValueError(f'names has {len(labels)} labels for {len(runs)} curves')
        self._overlay = (probs, labels, targets)
        # 'viridis', or the curves in shades of a channel color ('channel' takes it from the sweep,
        # or a noise class name such as 'Depolarization' for a list of runs): δ = 0 black, then light to full
        self._palette = palette
        self._deltas = [float(getattr(r, 'noise_delta', 0.0)) for r in runs]
        self._noise = getattr(result, 'noise_type', '') if isinstance(result, MultiRunHistory) else ''

    def plot(self) -> None:
        if self._overlay is not None:
            self._plot_overlay()
            return
        import numpy as np
        import matplotlib.pyplot as plt

        rh = self.run_history
        sol_indices = self._target_indices

        probs_list = [s.probabilities for s in rh.states]

        steps = list(range(len(probs_list)))

        p_success = [
            float(sum(p[i] for i in sol_indices))
            for p in probs_list
        ]

        def coherence(p: np.ndarray) -> float:
            p = p[p > 0]
            return float(-np.sum(p * np.log2(p)))

        cr_values = [coherence(p) for p in probs_list]

        m_values = [
            majorization_persistence(probs_list[k - 1], probs_list[k])
            for k in range(1, len(probs_list))
        ]
        k_maj = next((k + 1 for k, m in enumerate(m_values) if m < 0), None)

        fig, ax1 = plt.subplots(figsize=(8, 5))
        ax2 = ax1.twinx()

        ax1.plot(steps, p_success, color='steelblue', linewidth=2,
                 marker='o', markersize=6, label=r'$p_k$ (success probability)')
        ax2.plot(steps, cr_values, color='tomato', linewidth=2,
                 marker='s', markersize=6, linestyle='--',
                 label=r'$C_r(\rho_k)$ (coherence, bits)')

        if k_maj is not None:
            ax1.axvline(k_maj, color='gray', linewidth=1, linestyle=':',
                        label=f'arrow breaks at k={k_maj}')

        ax1.set_xlabel('Iteration k', fontsize=16)
        ax1.set_ylabel(r'$p_k$', fontsize=16, color='steelblue')
        ax2.set_ylabel(r'$C_r(\rho_k)$ (bits)', fontsize=16, color='tomato')
        ax1.set_title(
            f'Success Probability & Coherence  —  {self._algo_name}  ({rh.n_qubits} qubits)',
            fontsize=15,
        )
        ax1.set_ylim(0, 1.05)
        ax1.set_xticks(steps)
        ax1.tick_params(labelsize=13)
        ax2.tick_params(labelsize=13)

        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, fontsize=15)

        plt.tight_layout()
        plt.savefig(self._filepath('png'), dpi=150)
        self._show_fullscreen(fig)

    def _plot_overlay(self) -> None:
        import matplotlib.pyplot as plt

        probs, labels, targets = self._overlay
        K = len(probs[0])
        steps = list(range(K))
        if self._palette == 'viridis':
            colors = plt.cm.viridis(np.linspace(0, 0.85, len(probs)))
        else:
            from graphs.plot_noise_robustness import _channel_shades
            colors = _channel_shades(self._noise if self._palette == 'channel' else self._palette, self._deltas)

        fig, ax = plt.subplots(figsize=(8, 5))
        snaps = []   # (p, k, color) of the segments drawn snapped once the layout is final
        any_broken = False
        for seq, label, color in zip(probs, labels, colors):
            p = [float(sum(q[i] for i in targets)) for q in seq]
            m = [majorization_persistence(seq[k - 1], seq[k]) for k in range(1, len(seq))]
            broken = [k + 1 for k, v in enumerate(m) if v < -ARROW_TOL]
            any_broken = any_broken or bool(broken)
            if self._mark == 'snap':
                # the legend gets a proxy; markers and whole segments go unlabeled
                ax.plot([], [], color=color, linewidth=2, marker='o', markersize=6, label=label)
                ax.plot(steps, p, color=color, linestyle='none', marker='o', markersize=6)
                for k in range(1, K):
                    if k in broken:
                        snaps.append((p, k, color))
                    else:
                        ax.plot([k - 1, k], [p[k - 1], p[k]], color=color, linewidth=2)
            else:
                ax.plot(steps, p, color=color, linewidth=2, marker='o', markersize=6, label=label)
            for k in broken:
                if self._mark == 'circle':
                    ax.plot([k], [p[k]], 'o', markersize=15, markerfacecolor='none',
                            markeredgecolor=color, markeredgewidth=2)
                elif self._mark == 'nprec':
                    ax.annotate(r'$\nprec$', xy=((k - 0.5), (p[k - 1] + p[k]) / 2), xytext=(0, 9),
                                textcoords='offset points', ha='center', va='bottom', fontsize=15, color=color)

        if getattr(self.run_history, 'algorithm_name', '') == 'grover':
            # the optimal count, not the last step: a run can go past it
            from algorithms.Quantum.Grover import optimal_iterations
            k_opt = optimal_iterations(self.run_history.n_qubits, len(targets))
            ax.axvline(k_opt, color='gray', linewidth=1, linestyle=':', label=rf'$k_{{opt}} = {k_opt}$')

        ax.set_xlabel('Iteration k', fontsize=16)
        ax.set_ylabel(r'$p_k$ (success probability)', fontsize=16)
        if self._title != 'none':   # 'none' leaves the plot without a title, when the caption already says it
            ax.set_title(self._title or f'Success probability, {self._algo_name} ({self.run_history.n_qubits} qubits)',
                         fontsize=15)
        ax.set_ylim(0, 1.05)
        ax.set_xlim(-0.3, K - 0.7)
        ax.set_xticks(steps)
        ax.tick_params(labelsize=13)
        # the legend says what each color and each symbol is; which steps break is in the curves
        handles, names = ax.get_legend_handles_labels()
        handler_map = {}
        if any_broken:
            from matplotlib.lines import Line2D
            if self._mark == 'snap':
                key = Line2D([], [], color='gray', linewidth=2)
                handler_map[key] = _SnapHandler()
            elif self._mark == 'circle':
                key = Line2D([], [], linestyle='none', marker='o', markersize=12, markerfacecolor='none',
                             markeredgecolor='gray', markeredgewidth=2)
            else:
                key = Line2D([], [], linestyle='none', marker=r'$\nprec$', markersize=14, color='gray')
            handles.append(key)
            names.append(r'$p^{k-1} \, \nprec \, p^{k}$')
        ax.legend(handles, names, handler_map=handler_map, fontsize=11)

        plt.tight_layout()
        for p, k, color in snaps:
            self._snapped(fig, ax, (k - 1, p[k - 1]), (k, p[k]), color)
        plt.savefig(self._filepath('png'), dpi=150)
        self._show_fullscreen(fig)

    @staticmethod
    def _snapped(fig, ax, a, b, color) -> None:
        """The segment from a to b cut in the middle like \\flechar in the thesis
        tables: the first half bends up and the second starts from below.

        Built in inches around the midpoint, so the cut keeps its size and shape
        whatever the axis scales; called after the layout is final.
        """
        import matplotlib.transforms as mtransforms
        pa, pb = ax.transData.transform(a), ax.transData.transform(b)
        mid = (np.asarray(a) + np.asarray(b)) / 2
        vec = (pb - pa) / fig.dpi                       # the segment, in inches
        u = vec / np.linalg.norm(vec)
        v = np.array([-u[1], u[0]])                     # its normal, to the left
        half = vec / 2
        far, near, up = 2.4 / 25.4, 1.2 / 25.4, 1.8 / 25.4  # the cut, in inches
        anchor = fig.dpi_scale_trans + mtransforms.ScaledTranslation(mid[0], mid[1], ax.transData)
        left = np.array([-half, -far * u, -near * u + up * v])
        right = np.array([near * u - up * v, far * u, half])
        for piece in (left, right):
            ax.plot(piece[:, 0], piece[:, 1], color=color, linewidth=2, transform=anchor,
                    solid_capstyle='round', solid_joinstyle='round')
