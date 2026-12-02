import os

import numpy as np

from graphs.grapher import Grapher
from models.run_history import MultiRunHistory

_FILES_DIR = os.path.join(os.path.dirname(__file__), 'results')
# Same hex values as the noise colors in documents/thesis/changes_thesis.tex (nbitflip, nphaseflip, ...), keyed by noise class name
_NOISE_COLORS = {
    'BitFlip':          '#FF8C00',
    'PhaseFlip':        '#8B4513',
    'BitPhaseFlip':     '#228B22',
    'Depolarization':   '#DB7093',
    'AmplitudeDamping': '#008080',
    'PhaseDamping':     '#9370DB',
}
_FALLBACK_COLORS = ['#4D4D4D', '#1F4E9B', '#9E1B32', '#9A8C00']
_LOC_ALIASES = {
    'top-right': 'upper right',
    'bottom-left': 'lower left',
}


# The names the thesis uses for each channel, for the legends
_NOISE_NAMES = {
    'Depolarization':   'Depolarizing',
    'AmplitudeDamping': 'Amplitude damping',
    'PhaseDamping':     'Phase damping',
    'BitFlip':          'Bit flip',
    'PhaseFlip':        'Phase flip',
    'BitPhaseFlip':     'Bit-phase flip',
}


def _noise_color(noise_type: str, index: int = 0) -> str:
    """The thesis color of a noise channel, or a neutral one for anything the thesis does not color."""
    return _NOISE_COLORS.get(noise_type, _FALLBACK_COLORS[index % len(_FALLBACK_COLORS)])


def _channel_shades(noise_type: str, deltas) -> list:
    """Colors for the curves of one channel at several δ: black for δ = 0, and the channel
    color from 40 % to full as δ grows, like the light and dark arrows of the thesis tables."""
    from matplotlib.colors import to_rgb
    base = np.array(to_rgb(_noise_color(noise_type)))
    noisy = sorted({float(d) for d in deltas if float(d) > 0})
    ts = np.linspace(0.4, 1.0, len(noisy)) if len(noisy) > 1 else [1.0]
    shade = {d: tuple(1 - t * (1 - base)) for d, t in zip(noisy, ts)}
    return [(0.0, 0.0, 0.0) if float(d) == 0 else shade[float(d)] for d in deltas]


def _delta_label(value: float) -> str:
    """A critical δ with enough decimals to be worth reading.

    Three is where the per-iteration thresholds live. A per-gate one sits near
    1e-4 and would render as 0.000, so it gets two more.
    """
    return f'{value:.3f}' if value == 0 or abs(value) >= 1e-3 else f'{value:.5f}'


def _tidy_rate_axis(ax) -> None:
    """Move the δ axis onto a shared power of ten when the sweep is very narrow.

    At a few 1e-4 wide the default tick labels carry so many zeros that they run
    into each other.
    """
    low, high = ax.get_xlim()
    if high - low >= 1e-2:
        return
    ax.ticklabel_format(axis='x', style='sci', scilimits=(0, 0), useMathText=True)
    ax.xaxis.get_offset_text().set_fontsize(ax.xaxis.get_ticklabels()[0].get_fontsize())


class PlotNoiseRobustness(Grapher):
    name = 'robustness'

    def __init__(self, result: MultiRunHistory | list[MultiRunHistory], source_name: str = '', o: str | None = None,
                 show_info: bool = True, p: str = 'bottom-left', title: str = ''):
        self._results = result if isinstance(result, list) else [result]
        self._multi = isinstance(result, list)
        self._custom_name = o
        self._show_info = show_info
        if p not in _LOC_ALIASES:
            raise ValueError(f'p must be one of {sorted(_LOC_ALIASES)}, got {p!r}')
        self._loc = _LOC_ALIASES[p]
        # 'none' leaves the plot without a title, when the caption already says it
        self._title = title

    def plot(self) -> None:
        if self._multi:
            self._plot_multi()
        else:
            self._plot_single()

    def _plot_single(self) -> None:
        import matplotlib.pyplot as plt

        r = self._results[0]
        deltas = np.array(r.delta_values)
        pmaxs  = np.array(r.pmax_values)

        fig, ax = plt.subplots(figsize=(14, 9))

        ax.plot(deltas, pmaxs, color=_noise_color(r.noise_type), linewidth=3,
                label=r'$p_{\max}(\delta)$')

        pmin_label = rf'$p_{{\min}}={r.p_min:.3f}$' if self._show_info else r'$p_{\min}$'
        ax.axhline(r.p_min, color='red', linewidth=2, linestyle='--',
                   label=pmin_label)

        if r.delta_maj is not None:
            maj_label = rf'$\delta_{{\rm maj}}\approx{_delta_label(r.delta_maj)}$' if self._show_info else r'$\delta_{\rm maj}$'
            ax.axvline(r.delta_maj, color='gray', linewidth=2, linestyle=':',
                       label=maj_label)

        if r.delta_adv is not None:
            adv_label = rf'$\delta_{{\rm adv}}\approx{_delta_label(r.delta_adv)}$' if self._show_info else r'$\delta_{\rm adv}$'
            ax.axvline(r.delta_adv, color='red', linewidth=2, linestyle=':',
                       label=adv_label)

        if r.delta_maj is not None and r.delta_adv is not None:
            ax.axvspan(r.delta_maj, r.delta_adv, alpha=0.15, color='gray')

        noise_label = r.noise_type.replace('_', ' ')
        title = ax.set_title(f'Grover ($n={r.n}$) with {noise_label} noise', fontsize=self._fs(fig, 34))
        xlabel = ax.set_xlabel(rf'{r.rate_label} error rate $\delta$', fontsize=self._fs(fig, 28))
        ylabel = ax.set_ylabel('maximum success probability', fontsize=self._fs(fig, 28))
        ax.tick_params(labelsize=self._fs(fig, 30))
        ax.set_xlim(r.delta_values[0], r.delta_values[-1])
        ax.set_ylim(0, 1.05)
        ax.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
        _tidy_rate_axis(ax)
        legend = ax.legend(fontsize=self._fs(fig, 26), loc=self._loc)
        plt.tight_layout()

        self._install_responsive_fonts(fig, [
            (title, 34),
            (xlabel, 28),
            (ylabel, 28),
            (ax.get_xticklabels() + ax.get_yticklabels(), 30),
            (legend.get_texts(), 26),
        ])

        os.makedirs(_FILES_DIR, exist_ok=True)
        fname = self._custom_name if self._custom_name else f'{r.n}q_{r.noise_type}_noise_robustness'
        path = os.path.join(_FILES_DIR, f'{fname}.png')
        plt.savefig(path, dpi=150, bbox_inches='tight')
        self._show_fullscreen(fig)

    def _plot_multi(self) -> None:
        import matplotlib.pyplot as plt
        from matplotlib.lines import Line2D

        fig, ax = plt.subplots(figsize=(14, 9))

        noise_handles = []
        noise_labels = []
        for i, r in enumerate(self._results):
            color = _noise_color(r.noise_type, i)
            deltas = np.array(r.delta_values)
            pmaxs = np.array(r.pmax_values)
            noise_label = _NOISE_NAMES.get(r.noise_type, r.noise_type.replace('_', ' '))

            if self._show_info:
                maj_str = rf'$\delta_{{\rm maj}}={_delta_label(r.delta_maj)}$' if r.delta_maj is not None else rf'$\delta_{{\rm maj}}=\varnothing$'
                adv_str = rf'$\delta_{{\rm adv}}={_delta_label(r.delta_adv)}$' if r.delta_adv is not None else rf'$\delta_{{\rm adv}}=\varnothing$'
                line_label = rf'$p_{{\max}}$ {noise_label} ({maj_str}, {adv_str})'
            else:
                line_label = noise_label   # the axis already says p_max
            line, = ax.plot(deltas, pmaxs, color=color, linewidth=3,
                             label=line_label)
            noise_handles.append(line)
            noise_labels.append(line.get_label())

            if r.delta_maj is not None:
                ax.plot([r.delta_maj], [float(np.interp(r.delta_maj, deltas, pmaxs))],
                        marker='o', markersize=11, color=color,
                        markeredgecolor='white', markeredgewidth=1.5, zorder=5)

            if r.delta_adv is not None:
                ax.plot([r.delta_adv], [float(np.interp(r.delta_adv, deltas, pmaxs))],
                        marker='s', markersize=12, markerfacecolor='white',
                        markeredgecolor=color, markeredgewidth=2.5, zorder=5)

        pmin_handle, pmin_label = None, None
        seen_pmins = set()
        for r in self._results:
            # p_min es None cuando el barrido no compara contra un umbral de
            # ventaja, que es el caso de todo lo que no sea busqueda
            if r.p_min is not None and r.p_min not in seen_pmins:
                pmin_text = rf'$p_{{\min}}={r.p_min:.3f}$' if self._show_info else r'$p_{\min}$'
                pmin_handle = ax.axhline(r.p_min, color='red', linewidth=2, linestyle='--',
                                          label=pmin_text)
                pmin_label = pmin_handle.get_label()
                seen_pmins.add(r.p_min)

        # a marker goes in the legend only if some curve has it, so a sweep without
        # an advantage threshold (the QFT) does not show the δ_adv square
        proxy = []
        if any(r.delta_maj is not None for r in self._results):
            proxy.append(Line2D([0], [0], marker='o', color='gray', markerfacecolor='gray',
                                markersize=11, linestyle='none', label=r'$\delta_{\rm maj}$'))
        if any(r.delta_adv is not None for r in self._results):
            proxy.append(Line2D([0], [0], marker='s', color='gray', markerfacecolor='white',
                                markersize=12, markeredgewidth=2.5, linestyle='none',
                                label=r'$\delta_{\rm adv}$'))
        top_handles = ([pmin_handle] if pmin_handle is not None else []) + proxy
        top_labels = ([pmin_label] if pmin_label is not None else []) + [h.get_label() for h in proxy]
        legend = ax.legend(top_handles + noise_handles, top_labels + noise_labels,
                            fontsize=self._fs(fig, 18), loc=self._loc)

        n_vals = sorted({r.n for r in self._results})
        n_str = ', '.join(str(n) for n in n_vals)
        # el algoritmo sale de la corrida y no de una constante, porque el mismo
        # barrido corre sobre cualquiera
        algo = self._results[0].runs[0].algorithm_name or 'algorithm'
        algo = {'qft': 'QFT'}.get(algo, algo.title())
        title = None if self._title == 'none' else ax.set_title(
            self._title or f'{algo} ($n={n_str}$) noise robustness comparison', fontsize=self._fs(fig, 34))
        xlabel = ax.set_xlabel(rf'{self._results[0].rate_label} error rate $\delta$', fontsize=self._fs(fig, 28))
        # the QFT has no marked element: what is plotted is the most likely element at the
        # end, which with enough noise stops being the right answer
        what = rf'$p_{{\max}}$ (most likely element)' if algo == 'QFT' else rf'$p_{{\max}}$ (success probability)'
        ylabel = ax.set_ylabel(what, fontsize=self._fs(fig, 28))
        ax.tick_params(labelsize=self._fs(fig, 30))
        ax.set_ylim(0, 1.05)
        ax.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
        _tidy_rate_axis(ax)
        plt.tight_layout()

        self._install_responsive_fonts(fig, ([(title, 34)] if title is not None else []) + [
            (xlabel, 28),
            (ylabel, 28),
            (ax.get_xticklabels() + ax.get_yticklabels(), 30),
            (legend.get_texts(), 18),
        ])

        os.makedirs(_FILES_DIR, exist_ok=True)
        fname = self._custom_name if self._custom_name else 'multi_noise_robustness'
        path = os.path.join(_FILES_DIR, f'{fname}.png')
        plt.savefig(path, dpi=150, bbox_inches='tight')
        self._show_fullscreen(fig)
