from graphs.grapher import Grapher
from models.quantum_state import QuantumState


class PlotHistogram(Grapher):
    name = 'histogram'
    """
    Histograma de probabilidades normalizadas para cualquier algoritmo cuántico.

    Muestra un gráfico de barras con la probabilidad de cada estado de la base
    computacional (eje Y de 0 a 1), con slider para navegar entre pasos.
    Una línea de referencia en 1/N indica la distribución uniforme.

    Funciona con RunHistory de cualquier algoritmo (Grover, Deutsch-Jozsa, QFT)
    y con experimentos (QFTShots, GroverShots).
    """

    def plot(self) -> None:
        import numpy as np
        import matplotlib.pyplot as plt
        from matplotlib.widgets import Slider

        rh = self.run_history
        n = rh.n_qubits
        N = 2 ** n

        # Recolectar todos los estados disponibles en la historia de ejecución
        frames: list[tuple[str, np.ndarray]] = [(rh.initial_state.label or 'initial', rh.initial_state.probabilities)]
        for step in rh.steps:
            for substep in step.substeps:
                if substep is None:
                    continue
                probs = substep.probabilities if isinstance(substep, QuantumState) else substep.probabilities
                frames.append((substep.label, probs))

        step_labels = [label for label, _ in frames]
        vectors = [vec for _, vec in frames]

        # Etiquetas binarias para el eje X
        x_labels = [f'|{format(i, f"0{n}b")}⟩' for i in range(N)]
        uniform = 1 / N
        target_indices = self._target_indices
        target_label = '  '.join(f'|{format(i, f"0{n}b")}⟩' for i in target_indices)
        bar_colors = ['#e05c2a' if i in target_indices else '#2481be' for i in range(N)]

        def draw(ax, m):
            ax.cla()
            ax.bar(x_labels, vectors[m], color=bar_colors, edgecolor='white', linewidth=0.5)
            ax.axhline(uniform, color='#e74c3c', linewidth=1.5, linestyle='--',
                       label=f'uniforme  1/{N} = {uniform:.4f}')
            ax.set_ylim(0, 1)
            ax.set_ylabel('Probability', fontsize=28)
            ax.set_xlabel('State', fontsize=28)
            ax.tick_params(axis='x', rotation=45, labelsize=20)
            ax.tick_params(axis='y', labelsize=20)
            ax.set_title(
                f'{self._algo_name}  |  {n} qubits  |  marked: {target_label}  —  {step_labels[m]}',
                fontsize=26,
            )
            ax.legend(fontsize=20)
            ax.spines[['top', 'right']].set_visible(False)

        fig, ax = plt.subplots(figsize=(15, 8))
        plt.subplots_adjust(bottom=0.2)
        draw(ax, len(frames) - 1)

        ax_slider = plt.axes([0.15, 0.06, 0.7, 0.05])
        slider = Slider(ax_slider, 'Step', 0, len(frames) - 1,
                        valinit=len(frames) - 1, valstep=1, color='#8e44ad')
        slider.label.set_fontsize(18)
        slider.valtext.set_fontsize(18)

        def on_slider_change(_):
            draw(ax, int(slider.val))
            fig.canvas.draw_idle()

        slider.on_changed(on_slider_change)

        fig.savefig(self._filepath('png'), dpi=150, bbox_inches='tight')
        self._show_fullscreen(fig)
