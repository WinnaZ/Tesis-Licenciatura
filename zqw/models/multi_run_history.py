from __future__ import annotations

from models.run_history import RunHistory


class MultiRunHistory:
    def __init__(self, n: int, noise_type: str, p_min: float, delta_values: list[float]):
        self.n = n                                   # number of qubits
        self.noise_type = noise_type                 # snake_case name of the noise channel
        self.p_min = p_min                           # Gawron criterion: minimum success probability to beat classical search
        self.delta_values = delta_values             # list of swept noise parameter values
        self.histories: list[RunHistory] = []        # one RunHistory per delta value, in order
        self.pmax_values: list[float] = []           # max success probability at each delta
        self.arrow_broken_values: list[bool] = []    # whether the majorization arrow broke at each delta
        self.delta_maj: float | None = None          # smallest delta where the majorization arrow first breaks
        self.delta_adv: float | None = None          # smallest delta where pmax drops below p_min (advantage lost)

    def register(self, history: RunHistory, pmax: float, arrow_broken: bool) -> None:
        self.histories.append(history)
        self.pmax_values.append(pmax)
        self.arrow_broken_values.append(arrow_broken)

    def __len__(self) -> int:
        return len(self.histories)

    def __iter__(self):
        return iter(self.histories)
