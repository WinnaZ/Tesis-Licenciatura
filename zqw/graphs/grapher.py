import os
from abc import ABC, abstractmethod

from models import RunHistory

_FILES_DIR = os.path.join(os.path.dirname(__file__), 'results')


class Grapher(ABC):
    """
    Base class for algorithm visualizations.

    Each plot type is its own subclass. All subclasses receive the run history
    via __init__, implement plot(), and can use _show_fullscreen as a shared utility.
    """

    def __init__(self, run_history: RunHistory, source_name: str = '', o: str | None = None):
        self.run_history = run_history
        self._source_prefix = source_name.rsplit('_', 1)[0] if '_' in source_name else source_name
        self._custom_name = o

    @abstractmethod
    def plot(self) -> None: ...

    @property
    def _algo_name(self) -> str:
        return self._source_prefix.replace('_', ' ').title() if self._source_prefix else 'Algorithm'

    @property
    def _target_indices(self) -> list[int]:
        import numpy as np
        probs = self.run_history.final_state.probabilities
        N = len(probs)
        threshold = max(2.0 / N, probs.mean() + probs.std())
        targets = list(np.where(probs > threshold)[0])
        return targets if targets else [int(np.argmax(probs))]

    def _filepath(self, ext: str) -> str:
        os.makedirs(_FILES_DIR, exist_ok=True)
        if self._custom_name:
            return os.path.join(_FILES_DIR, f'{self._custom_name}.{ext}')
        prefix = f'{self._source_prefix}_' if self._source_prefix else ''
        n = self.run_history.n_qubits
        return os.path.join(_FILES_DIR, f'{prefix}{n}q_{self.name}.{ext}')

    # --- responsive fonts: keep point sizes a constant fraction of figure
    # height as the window is resized (font sizes are otherwise baked in at
    # creation, so a maximized window leaves the text relatively huge).
    _BASE_HEIGHT = 9  # figure height (inches) the reference font sizes are tuned against

    def _fs(self, fig, base: float) -> float:
        return base * fig.get_size_inches()[1] / self._BASE_HEIGHT

    def _install_responsive_fonts(self, fig, targets: list[tuple[object, float]]) -> None:
        def _on_resize(event):
            scale = fig.get_size_inches()[1] / self._BASE_HEIGHT
            for artist, base in targets:
                if artist is None:
                    continue
                for a in (artist if isinstance(artist, (list, tuple)) else [artist]):
                    a.set_fontsize(base * scale)
            fig.canvas.draw_idle()
        fig.canvas.mpl_connect('resize_event', _on_resize)

    @staticmethod
    def _show_fullscreen(fig) -> None:
        import matplotlib.pyplot as plt
        manager = fig.canvas.manager
        manager.resize(*manager.window.maxsize())
        plt.show()
