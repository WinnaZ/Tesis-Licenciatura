from graphs.grapher import Grapher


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

        rh = self.run_history
        labeled = [('inicial', rh.initial_state.probabilities)]
        for i, step in enumerate(rh.steps):
            has_oracle = step.substeps[0] is not None
            label = f'paso {i+1} — difusión' if has_oracle else f'paso {i+1}'
            labeled.append((label, step.final_state.probabilities))

        n = rh.n_qubits
        N = rh.initial_state.n_states
        colors = plt.cm.viridis(np.linspace(0, 1, len(labeled)))

        fig, ax = plt.subplots(figsize=(8, 5))
        x_norm = np.linspace(0, 1, N + 1)
        for m, (label, probs) in enumerate(labeled):
            lorenz = np.clip(np.concatenate([[0], np.cumsum(np.sort(probs)[::-1])]), 0, 1)
            ax.plot(x_norm, lorenz, color=colors[m], marker='.', markersize=4, label=label)

        ax.set_xlabel('x / N', fontsize=30)
        ax.set_ylabel(r'$\sum p^m_{[x\']}$', fontsize=18)
        ax.set_title(f'Diagrama de Lorenz — Grover ({n} qubits)', fontsize=22)
        ax.set_ylim(0, 1)
        ax.autoscale(False)
        ax.tick_params(labelsize=16)
        ax.legend(fontsize=30)
        plt.tight_layout()
        plt.savefig(self._filepath('png'), dpi=150)

        self._show_fullscreen(fig)
