import matplotlib.pyplot as plt
import numpy as np


def _show_fullscreen(fig) -> None:
    manager = fig.canvas.manager
    manager.resize(*manager.window.maxsize())
    plt.show()


def plot_amplitud(history: list) -> None:
    from matplotlib.animation import FuncAnimation
    from matplotlib.widgets import Slider

    initial, history = history[0], history[1:]
    step_labels = ['inicial'] + [label for i in range(len(history)) for label in (f'paso {i+1} — oráculo', f'paso {i+1} — difusión')]
    vectors = [initial] + [state for paso in history for state in paso]

    n = int(np.log2(len(vectors[0])))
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
    anim.save('grover_amplitud.gif', writer='pillow', dpi=100)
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

    _show_fullscreen(fig)

#TODO: Normalize
def plot_lorenz(history: list) -> None:
    initial, history = history[0], history[1:]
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
    plt.savefig('grover_lorenz.png', dpi=150)
    
    _show_fullscreen(fig)
