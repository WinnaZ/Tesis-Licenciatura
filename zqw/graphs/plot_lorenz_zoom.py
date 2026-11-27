import os

import numpy as np

from graphs.grapher import Grapher
from models import RunHistory
from models.run_history import ARROW_TOL, MultiRunHistory

_FILES_DIR = os.path.join(os.path.dirname(__file__), 'results')
_INK = '#1c1c2e'
_STYLE = {'font.size': 13, 'axes.spines.top': False, 'axes.spines.right': False,
          'axes.edgecolor': '#555555', 'axes.labelcolor': _INK,
          'xtick.color': '#555555', 'ytick.color': '#555555',
          'axes.grid': True, 'grid.color': '#e6e6e6', 'grid.linewidth': 0.8}
_PLURAL = {'step': 'steps', 'iteration': 'iterations'}
_MAX_LEGEND = 5   # with more curves than this the steps go on a colorbar


class PlotLorenzZoom(Grapher):
    """Lorenz curves of every step, with a zoom of a few steps as a second panel.

    Takes a sweep (MultiRunHistory) and the δ to draw, or a single RunHistory.
    `points` > 0 zooms the first points of the curves, < 0 the last ones (where a
    break by the tail of the distribution shows up), and 0 draws no zoom.
    `zoom='inset'` draws the zoom inside the main panel, in its empty lower right
    corner, instead of as a second panel beside it. By
    default the zoom shows the steps around the transitions where the
    majorization arrow breaks. With a zoom it also writes `<name>_recuadros.tex`,
    two TikZ rectangles in fractions of the image: the zoomed region on the left
    panel and the box of the right panel, so the thesis can draw them over it.
    """
    name = 'lorenz_zoom'

    def __init__(self, result: MultiRunHistory | RunHistory, source_name: str = '', o: str | None = None,
                 d: float = 0.0, steps: str = '', points: int = 3, names: str = '', title: str = '',
                 word: str = 'step', zoom: str = 'side'):
        if zoom not in ('side', 'inset'):
            raise ValueError(f"zoom must be 'side' or 'inset', got {zoom!r}")
        self._zoom_mode = zoom
        if isinstance(result, MultiRunHistory):
            deltas = np.asarray(result.delta_values, dtype=float)
            i = int(np.argmin(np.abs(deltas - float(d))))
            self._delta = float(deltas[i])
            run = result.runs[i]
            self._probs = [np.asarray(p, dtype=float) for p in result.probs_of(run)]
            m = np.asarray(result.m_values_of(run), dtype=float)
        else:
            self._delta = None
            run = result
            self._probs = [np.asarray(s.probabilities, dtype=float) for s in run.states]
            m = None
        super().__init__(run, source_name, o)
        self._names = names.split(',') if names else [s.label or str(k) for k, s in enumerate(run.states)]
        self._points = int(points)
        self._title = title
        self._word = word
        if steps:
            self._steps = [int(k) for k in str(steps).split(',')]
        else:
            self._steps = self._broken_steps(m)

    def _broken_steps(self, m) -> list[int]:
        # M(k) compares step k with step k+1, so a broken transition brings both
        if m is None:
            m = [np.min(self._lorenz(k + 1) - self._lorenz(k)) for k in range(len(self._probs) - 1)]
        broken = [k for k, v in enumerate(m) if v < -ARROW_TOL]
        if not broken:
            return [len(self._probs) - 2, len(self._probs) - 1]
        return sorted({j for k in broken for j in (k, k + 1)})

    def _lorenz(self, k: int) -> np.ndarray:
        return np.concatenate([[0.0], np.cumsum(np.sort(self._probs[k])[::-1])])

    def plot(self) -> None:
        import matplotlib.pyplot as plt

        with plt.rc_context(_STYLE):
            K = len(self._probs)
            N = len(self._probs[0])
            colors = plt.cm.viridis(np.linspace(0, 1, K))
            x = np.arange(N + 1) / N
            curves = [self._lorenz(k) for k in range(K)]
            zoom = self._points != 0

            inset = zoom and self._zoom_mode == 'inset'
            if inset:
                # every Lorenz curve runs on or above the diagonal, so a box whose
                # top stays left of where it starts lies entirely below them
                fig, left = plt.subplots(figsize=(9.5, 6.6))
                right = left.inset_axes([0.53, 0.06, 0.44, 0.44])
            elif zoom:
                fig, (left, right) = plt.subplots(1, 2, figsize=(13.5, 5.6))
                fig.subplots_adjust(wspace=0.32)
            else:
                fig, left = plt.subplots(figsize=(8.5, 5.6))
            marker = dict(marker='o', ms=3.5) if N <= 32 else {}
            # earlier steps on top, so a curve hidden under later ones still shows
            for k, F in enumerate(curves):
                left.plot(x, F, color=colors[k], lw=1.6, label=self._names[k], zorder=2 + K - k, **marker)
            left.set_xlim(0, 1)
            left.set_ylim(0, 1.02)
            left.set_xlabel('x / N')
            left.set_ylabel('cumulative probability')
            if self._title:
                title = self._title
            elif self._delta is None:
                title = 'Lorenz curves'
            else:
                title = rf'Lorenz curves at $\delta = {self._delta:g}$'
            left.set_title(title, fontsize=13, color=_INK)

            if zoom:
                self._draw_zoom(right, curves, colors, x, N)
                if inset:
                    # inside the main panel the zoom needs no title or axis names of its own
                    right.set_title('')
                    right.set_xlabel('')
                    right.set_ylabel('')
                    right.tick_params(labelsize=8)
                    for text in right.texts:
                        text.set_fontsize(9)

            if K <= _MAX_LEGEND:
                left.legend(frameon=False, loc='upper left' if inset else 'lower right', fontsize=11)
            else:
                sm = plt.cm.ScalarMappable(cmap='viridis', norm=plt.Normalize(0, K - 1))
                axes = [left, right] if zoom and not inset else [left]
                cb = fig.colorbar(sm, ax=axes, ticks=range(K), fraction=0.025 if zoom and not inset else 0.05, pad=0.02)
                cb.ax.set_yticklabels(self._names, fontsize=10)
                cb.set_label(self._word)

            os.makedirs(_FILES_DIR, exist_ok=True)
            fname = self._custom_name if self._custom_name else f'{self.run_history.n_qubits}q_lorenz_zoom'
            path = os.path.join(_FILES_DIR, f'{fname}.png')
            fig.canvas.draw()
            bbox = fig.get_tightbbox(fig.canvas.get_renderer()).padded(0.1)
            plt.savefig(path, dpi=200, bbox_inches=bbox)
            if zoom:
                self._write_boxes(fig, left, right, bbox, os.path.join(_FILES_DIR, f'{fname}_recuadros.tex'))
        self._show_fullscreen(fig)

    def _draw_zoom(self, ax, curves, colors, x, N) -> None:
        from matplotlib.ticker import ScalarFormatter

        p = abs(self._points)
        head = self._points > 0
        if p == 1:
            self._draw_one_point(ax, curves, colors, x, N, 1 if head else N - 1, head)
        else:
            # the shared ends (0 and 1) would stretch the range, so they stay out of it
            idx = list(range(0, p + 1)) if head else list(range(N - p, N + 1))
            fit = idx[1:] if head else idx[:-1]
            ys = np.concatenate([curves[k][fit] for k in self._steps])
            lo, hi = ys.min(), ys.max()
            pad = 0.08 * (hi - lo)
            for k in self._steps:
                ax.plot(x[idx], curves[k][idx], color=colors[k], lw=2.4, marker='o', ms=8, mec='white', mew=1.5)
                end = idx[-1] if head else idx[0]
                ax.annotate(f'{self._word} {k}', xy=(x[end], curves[k][end]), xytext=(6 if head else -6, 0),
                            textcoords='offset points', va='center', ha='left' if head else 'right',
                            fontsize=11, color=_INK)
            span = p / N
            if head:
                ax.set_xlim(0, span * 1.3)
            else:
                ax.set_xlim(1 - span * 1.3, 1)
            ax.set_ylim(lo - pad, hi + pad)
            ax.set_xticks(x[idx])
            ax.set_xticklabels([f'{i}/{N}' if 0 < i < N else str(i // N) for i in idx])
        ax.yaxis.set_major_formatter(ScalarFormatter(useOffset=False))
        ax.set_xlabel('x / N')
        ax.set_ylabel('cumulative probability')
        plural = _PLURAL.get(self._word, self._word + 's').capitalize()
        listed = ', '.join(str(k) for k in self._steps[:-1]) + f' and {self._steps[-1]}'
        ax.set_title(f'{plural} {listed}, zoomed', fontsize=13, color=_INK)

    def _draw_one_point(self, ax, curves, colors, x, N, j: int, head: bool) -> None:
        # a break at a single point: the window is a sliver of the curves around
        # it, wide enough to show where the later curve crosses back above
        k1, k2 = self._steps[0], self._steps[-1]
        gap = curves[k2] - curves[k1]
        side = 1 if head else -1
        near = gap[j + side]
        t = abs(gap[j]) / (abs(gap[j]) + near) if gap[j] < 0 < near else 0.5
        far = x[j] + side * 2.2 * t / N
        back = x[j] - side * 0.25 * t / N
        top = max(self._steps, key=lambda k: curves[k][j])
        for k in self._steps:
            ax.plot(x, curves[k], color=colors[k], lw=2.4)
            ax.plot([x[j]], [curves[k][j]], 'o', color=colors[k], ms=9, mec='white', mew=1.5, zorder=5)
            # each label sits by its point, the upper one above and the lower one below
            ax.annotate(f'{self._word} {k}', xy=(x[j], curves[k][j]), xytext=(side * 8, 8 if k == top else -8),
                        textcoords='offset points', va='bottom' if k == top else 'top',
                        ha='left' if head else 'right', fontsize=11, color=_INK)
        # the range follows the slope toward the crossing; the other side is
        # almost vertical and just leaves through the edge
        ys = [curves[k][j] for k in self._steps] + [np.interp(far, x, curves[k]) for k in self._steps]
        lo, hi = min(ys), max(ys)
        pad = 0.12 * (hi - lo)
        ax.set_xlim(*sorted((back, far)))
        ax.set_ylim(lo - pad, hi + pad)
        ax.set_xticks([x[j]])
        ax.set_xticklabels([f'{j}/{N}'])

    @staticmethod
    def _write_boxes(fig, left, right, bbox, path: str) -> None:
        # display pixels to inches to fractions of the saved (cropped) image
        def frac(px, py):
            ix, iy = px / fig.dpi, py / fig.dpi
            return (ix - bbox.x0) / bbox.width, (iy - bbox.y0) / bbox.height

        # the region on the left is exactly what the right panel shows
        x0, x1 = right.get_xlim()
        y0, y1 = right.get_ylim()
        region = [frac(*left.transData.transform((x0, y0))), frac(*left.transData.transform((x1, y1)))]
        # a sliver would print as a dot, so the box gets a minimum size around it
        least = 0.015
        for axis in (0, 1):
            lo, hi = region[0][axis], region[1][axis]
            if hi - lo < least:
                mid = (lo + hi) / 2
                region[0] = tuple(mid - least / 2 if a == axis else v for a, v in enumerate(region[0]))
                region[1] = tuple(mid + least / 2 if a == axis else v for a, v in enumerate(region[1]))
        panel = right.get_window_extent()
        boxes = [region, [frac(panel.x0, panel.y0), frac(panel.x1, panel.y1)]]
        with open(path, 'w', encoding='utf-8') as f:
            f.write('% recuadros del PNG del mismo nombre, en fracciones de su ancho y su alto\n')
            for (ax0, ay0), (ax1, ay1) in boxes:
                f.write(f'\\draw[recuadro] ({ax0:.4f},{ay0:.4f}) rectangle ({ax1:.4f},{ay1:.4f});\n')
