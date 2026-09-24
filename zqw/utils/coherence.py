from __future__ import annotations

import numpy as np


def l1_coherence(rho: np.ndarray) -> float:
    """
    C_l1(ρ) = Σ_{i≠j} |ρ_ij|, normalizada por su maximo d-1.

    Es la suma del modulo de todo lo que esta fuera de la diagonal, o sea
    cuanta superposicion le queda al estado en la base computacional. Da 1 para
    la superposicion uniforme y 0 para cualquier estado incoherente.

    A diferencia de la entropia relativa de coherencia, que sale de la diagonal
    y de los autovalores, esta necesita cada |ρ_ij| por separado. Por eso hay
    que calcularla mientras ρ existe: de un estado que ya solo guarda sus
    probabilidades no se recupera.
    """
    dimension = rho.shape[0]
    fuera = np.sum(np.abs(rho)) - np.sum(np.abs(np.diag(rho)))
    return float(max(np.real(fuera), 0.0) / (dimension - 1))


def l1_coherence_of_amplitudes(amplitudes: np.ndarray) -> float:
    """Lo mismo para un estado puro, sin armar |ψ⟩⟨ψ|.

    Σ_{i,j} |a_i||a_j| = (Σ_i |a_i|)², asi que sale de una sola suma.
    """
    dimension = len(amplitudes)
    modulos = np.abs(amplitudes)
    fuera = float(modulos.sum() ** 2 - np.sum(modulos ** 2))
    return max(fuera, 0.0) / (dimension - 1)


def entropic_coherence(probabilities: np.ndarray, entropy: float) -> float:
    """
    C_re(ρ) = S(ρ_diag) - S(ρ), en bits. La entropia relativa de coherencia.

    Es la distancia al estado incoherente mas cercano, o sea cuanta informacion
    perdes si borras todo lo que esta fuera de la diagonal. Vale n bits para la
    superposicion uniforme de n qubits y 0 para un estado diagonal.

    A diferencia de la l1, esta sale de la diagonal y de los autovalores de ρ,
    que es justo lo que un estado aligerado ya guarda. Por eso se puede leer de
    corridas viejas donde ρ ya no esta.
    """
    p = np.asarray(probabilities, dtype=float)
    p = p[p > 1e-15]
    return float(-np.sum(p * np.log2(p)) - entropy)
