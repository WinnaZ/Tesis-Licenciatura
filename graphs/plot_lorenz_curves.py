import os

from graphs.grapher import Grapher

_FILES_DIR = os.path.join(os.path.dirname(__file__), '..', 'files')
os.makedirs(_FILES_DIR, exist_ok=True)


class PlotLorenzCurves(Grapher):
    name = 'lorenz_curves'
    """
    Lorenz diagram of probability concentration across Grover steps.

    Plots the cumulative sorted probabilities at each diffusion step,
    showing how amplitude concentrates toward the target state over iterations.
    """

    def plot(self) -> None:
        import matplotlib.pyplot as plt
        import numpy as np
        initial, history = self.history[0], self.history[1:]
        # only diffusion states (index 1 of each step) plus initial
        labeled = [('inicial', initial)] + [(f'paso {i+1} — difusión', paso[1]) for i, paso in enumerate(history)]
        n = int(np.log2(len(initial)))
        colors = plt.cm.viridis(np.linspace(0, 1, len(labeled)))

        fig, ax = plt.subplots(figsize=(8, 5))
        N = len(initial)
        x_norm = np.linspace(0, 1, N + 1)
        for m, (label, vec) in enumerate(labeled):
            probs = vec ** 2
            lorenz = np.concatenate([[0], np.cumsum(np.sort(probs)[::-1])])
            ax.plot(x_norm, lorenz, color=colors[m], marker='.', markersize=4, label=label)

        ax.set_xlabel('x / N', fontsize=30)
        ax.set_ylabel(r'$\sum p^m_{[x\']}$', fontsize=18)
        ax.set_title(f'Diagrama de Lorenz — Grover ({n} qubits)', fontsize=22)
        ax.set_ylim(0, 1)
        ax.tick_params(labelsize=16)
        ax.legend(fontsize=30)
        plt.tight_layout()
        plt.savefig(os.path.join(_FILES_DIR, 'grover_lorenz.png'), dpi=150)

        self._show_fullscreen(fig)
