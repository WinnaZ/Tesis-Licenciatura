from graphs.grapher import Grapher
from models import QuantumState, MeasurementResult


class PlotAmplitud(Grapher):
    name = 'amplitud'
    """
    Animated bar chart of Grover state amplitudes.

    Renders each oracle/diffusion step as a bar chart with a slider for
    interactive navigation, and exports the full sequence as a GIF.
    """

    _SUBLABELS = ['oráculo', 'difusión']

    def plot(self) -> None:
        import matplotlib.pyplot as plt
        import numpy as np
        from matplotlib.animation import FuncAnimation
        from matplotlib.widgets import Slider

        rh = self.run_history
        frames: list[tuple[str, np.ndarray]] = [('inicial', rh.initial_state.amplitudes)]

        for i, step in enumerate(rh.steps):
            for j, substep in enumerate(step.substeps):
                if substep is None:
                    continue
                if isinstance(substep, QuantumState):
                    sublabel = self._SUBLABELS[j] if j < len(self._SUBLABELS) else f'sub-paso {j}'
                    frames.append((f'paso {i+1} — {sublabel}', substep.amplitudes))
                elif isinstance(substep, MeasurementResult):
                    frames.append((f'paso {i+1} — medición', np.sqrt(substep.probabilities)))

        step_labels = [label for label, _ in frames]
        vectors = [vec for _, vec in frames]

        n = rh.n_qubits
        target_idx = 2**n - 1
        labels = [format(i, f'0{n}b') for i in range(2**n)]
        colors = ["#328a1e" if i == target_idx else "#2481be" for i in range(2**n)]
        max_ampl = max(np.abs(a).max() for a in vectors) * 1.15

        def draw(ax, m):
            ax.cla()
            ax.bar(labels, vectors[m], color=colors, edgecolor='white', linewidth=0.5)
            ax.set_ylim(-max_ampl, max_ampl)
            ax.axhline(0, color='black', linewidth=1)
            ax.set_ylabel('Amplitud', fontsize=24)
            ax.set_xlabel('Estado', fontsize=24)
            ax.tick_params(axis='x', rotation=60, labelsize=18)
            ax.tick_params(axis='y', labelsize=18)
            ax.set_title(f'Grover ({n} qubits) — {step_labels[m]}', fontsize=28)
            ax.spines[['top', 'right']].set_visible(False)

        # guardar gif
        fig_gif, ax_gif = plt.subplots(figsize=(12, 7))
        anim = FuncAnimation(fig_gif, lambda m: draw(ax_gif, m), frames=len(vectors), interval=700)
        anim.save(self._filepath('gif'), writer='pillow', dpi=100)
        plt.close(fig_gif)

        # grafico interactivo con slider
        fig, ax = plt.subplots(figsize=(15, 10))
        plt.subplots_adjust(bottom=0.2)
        draw(ax, 0)

        ax_slider = plt.axes([0.15, 0.06, 0.7, 0.05])
        slider = Slider(ax_slider, 'Paso', 0, len(vectors) - 1, valinit=0, valstep=1, color='#8e44ad')
        slider.label.set_fontsize(18)
        slider.valtext.set_fontsize(18)
        def on_slider_change(_):
            draw(ax, int(slider.val))
            fig.canvas.draw_idle()

        slider.on_changed(on_slider_change)

        self._show_fullscreen(fig)
