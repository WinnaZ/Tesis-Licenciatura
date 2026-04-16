import matplotlib.pyplot as plt
import numpy as np
from numpy.typing import NDArray


def _show_fullscreen(fig) -> None:
    manager = fig.canvas.manager
    manager.resize(*manager.window.maxsize())
    plt.show()


def plot_amplitud(history: list[NDArray[np.float64]]) -> None:
    from matplotlib.animation import FuncAnimation
    from matplotlib.widgets import Slider

    n = int(np.log2(len(history[0])))
    target_idx = 2**n - 1
    labels = [format(i, f'0{n}b') for i in range(2**n)]
    colors = ['#e74c3c' if i == target_idx else '#2980b9' for i in range(2**n)]
    max_ampl = max(np.abs(a).max() for a in history) * 1.15

    def draw(ax, m):
        ax.cla()
        ax.bar(labels, history[m], color=colors, edgecolor='white', linewidth=0.5)
        ax.set_ylim(-max_ampl, max_ampl)
        ax.axhline(0, color='black', linewidth=1)
        ax.set_ylabel('Amplitud', fontsize=18)
        ax.set_xlabel('Estado', fontsize=18)
        ax.tick_params(axis='x', rotation=60, labelsize=13)
        ax.tick_params(axis='y', labelsize=14)
        ax.set_title(f'Grover ({n} qubits) — paso {m} / {len(history)-1}', fontsize=20)
        ax.spines[['top', 'right']].set_visible(False)

    # guardar gif
    fig_gif, ax_gif = plt.subplots(figsize=(12, 7))
    anim = FuncAnimation(fig_gif, lambda m: draw(ax_gif, m), frames=len(history), interval=700)
    anim.save('grover_amplitud.gif', writer='pillow', dpi=100)
    plt.close(fig_gif)

    # grafico interactivo con slider
    fig, ax = plt.subplots(figsize=(15, 10))
    plt.subplots_adjust(bottom=0.2)
    draw(ax, 0)

    ax_slider = plt.axes([0.15, 0.06, 0.7, 0.05])
    slider = Slider(ax_slider, 'Paso', 0, len(history) - 1, valinit=0, valstep=1, color='#8e44ad')
    slider.label.set_fontsize(14)
    slider.valtext.set_fontsize(14)
    def on_slider_change(_):
        draw(ax, int(slider.val))
        fig.canvas.draw_idle()

    slider.on_changed(on_slider_change)

    _show_fullscreen(fig)


def plot_lorenz(history: list[NDArray[np.float64]]) -> None:
    n = int(np.log2(len(history[0])))
    colors = plt.cm.viridis(np.linspace(0, 1, len(history)))

    fig, ax = plt.subplots(figsize=(8, 5))
    for m, ampls in enumerate(history):
        probs = ampls ** 2
        lorenz = np.concatenate([[0], np.cumsum(np.sort(probs)[::-1])])
        ax.plot(lorenz, color=colors[m], marker='.', markersize=4, label=f'paso {m}')

    ax.set_xlabel('x')
    ax.set_ylabel(r'$\sum p^m_{[x\']}$')
    ax.set_title(f'Diagrama de Lorenz — Grover ({n} qubits)')
    ax.set_ylim(0, 1)
    ax.legend(fontsize=12)
    plt.tight_layout()
    plt.savefig('grover_lorenz.png', dpi=150)
    
    _show_fullscreen(fig)
