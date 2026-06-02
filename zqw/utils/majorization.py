from __future__ import annotations

import math

import numpy as np


def lorenz_curve(probs: np.ndarray) -> np.ndarray:
    """
    Returns the Lorenz curve as a length-(N+1) array starting at 0,
    i.e. [0, p[0]↓, p[0]↓+p[1]↓, ..., 1].
    """
    curve = np.concatenate([[0.0], np.cumsum(np.sort(probs)[::-1])])
    curve[-1] = 1.0  # pin to exact 1.0: √p²≠p in float causes cumsum to land at 1−ε
    return np.clip(curve, 0.0, 1.0)


def majorization_persistence(p_prev: np.ndarray, p_curr: np.ndarray) -> float:
    """
    M(k) = min_j ( cumsum_desc(p_curr)[j] - cumsum_desc(p_prev)[j] )

    Measures how well p_prev ≺ p_curr holds at each partial sum.
    M(k) >= 0 → majorization arrow holds at this step.
    M(k) < 0  → arrow breaks (there exists a partial sum violated).
    """
    s_prev = lorenz_curve(p_prev)[1:]
    s_curr = lorenz_curve(p_curr)[1:]
    return float(np.min(s_curr - s_prev))


def p_min_advantage(n: int, confidence: float = 0.95) -> float:
    """
    Minimum per-run success probability required to outperform classical search
    with the given confidence level within k_runs Grover re-runs (Gawron criterion).

    k_runs = floor(2/π * √N),  p_min = 1 - (1 - confidence)^(1/k_runs)
    """
    k_runs = math.floor(2 / math.pi * math.sqrt(2 ** n))
    return 1.0 - (1.0 - confidence) ** (1.0 / k_runs)
