from abc import ABC, abstractmethod


class Grapher(ABC):
    """
    Base class for algorithm visualizations.

    Each plot type is its own subclass. All subclasses receive the run history
    via __init__, implement plot(), and can use _show_fullscreen as a shared utility.
    """

    def __init__(self, history: list):
        self.history = history

    @abstractmethod
    def plot(self) -> None: ...

    @staticmethod
    def _show_fullscreen(fig) -> None:
        import matplotlib.pyplot as plt
        manager = fig.canvas.manager
        manager.resize(*manager.window.maxsize())
        plt.show()
