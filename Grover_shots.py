"""
Grover's Algorithm — Shots-based Analysis (1024 shots per step)
Same experiment as grover_majorization.py but using measurement sampling
instead of exact statevector, to simulate real quantum hardware behaviour.
Saves: grover_shots.png (same folder as this script)
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.cm as cm
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

#  Parameters 
N_QUBITS = 8
N_STATES = 2 ** N_QUBITS                           # 1024
R_OPT    = round((np.pi / 4) * np.sqrt(N_STATES))  # 25
SHOTS    = 1024
TARGET   = "0" * N_QUBITS                          # |0...0> as a bitstring

# N_STATES = 2**10 — a 10-qubit system has 2¹⁰ = 1024 possible basis states, which is the database size N from the paper.
# R_OPT is the optimal number of Grover iterations before measuring. It comes directly from the paper's formula r_opt = ⌊π/4 · √N⌋. With N=1024 that's π/4 · 32 ≈ 25.13, rounded to 25.
# TARGET = 0 — the target state |0...0⟩ corresponds to index 0 in the statevector array. More on why in a moment.
print(f"n={N_QUBITS} | N={N_STATES} states | r_opt={R_OPT} | shots={SHOTS}")


#  Circuit builders 
def append_oracle(qc, n):
    qc.x(range(n))
    qc.h(n - 1)
    qc.mcx(list(range(n - 1)), n - 1)
    qc.h(n - 1)
    qc.x(range(n))

def append_diffuser(qc, n):
    qc.h(range(n))
    qc.x(range(n))
    qc.h(n - 1)
    qc.mcx(list(range(n - 1)), n - 1)
    qc.h(n - 1)
    qc.x(range(n))
    qc.h(range(n))

def build_circuit_for_step(n, step):
    """Build one circuit with exactly `step` Grover iterations + measurement."""
    qc = QuantumCircuit(n, n)
    qc.h(range(n))
    for _ in range(step):
        append_oracle(qc, n)
        append_diffuser(qc, n)
    qc.measure(range(n), range(n))
    return qc


#  Build all 26 circuits (step 0 to r_opt) 
print("Building circuits...")
circuits = [build_circuit_for_step(N_QUBITS, step) for step in range(R_OPT + 1)]


#  Run all circuits in one batch 
print("Running all circuits (this may take a minute)...")
sim    = AerSimulator(method="statevector")
job    = sim.run(circuits, shots=SHOTS)
result = job.result()
print("Done.\n")


#  Extract empirical probabilities from counts 
# counts is a dict like {"0000000000": 512, "0000000001": 3, ...}
# We convert to a full probability vector over all 2^n states.
lorenz_curves = []
success_probs = []
all_counts    = []

print(f"{'Step':>5}  {'P(|0...0>)':>12}  {'counts(target)':>14}")
print("-" * 38)

for step in range(R_OPT + 1):
    counts = result.get_counts(step)
    all_counts.append(counts)

    # Build full probability vector (0 for unobserved states)
    probs = np.zeros(N_STATES)
    for bitstring, count in counts.items():
        # Qiskit bitstrings are little-endian: reverse to match index convention
        idx = int(bitstring[::-1], 2)
        probs[idx] = count / SHOTS

    sp = np.sort(probs)[::-1]
    lc = np.cumsum(sp)
    lorenz_curves.append(lc)

    p_target      = float(probs[0])   # |0...0> is index 0
    count_target  = counts.get(TARGET, 0)
    success_probs.append(p_target)
    print(f"{step:>5}  {p_target:>12.6f}  {count_target:>14}")


#  Approximate majorization check (noisy) 
ok = sum(
    np.all(lorenz_curves[m] <= lorenz_curves[m + 1] + 1e-10)
    for m in range(R_OPT)
)
print(f"\nApproximate majorization holds: {ok}/{R_OPT} transitions")
print("(violations expected due to shot noise)")


#  Plot 
fig, axes = plt.subplots(1, 2, figsize=(17, 5))
fig.suptitle(
    f"Grover — Shots-based  |  n={N_QUBITS}, N={N_STATES}, "
    f"r_opt={R_OPT}, shots={SHOTS}",
    fontsize=13
)

#  Panel 1: Lorenz diagram 
ax1   = axes[0]
cmap  = cm.plasma
for step, lc in enumerate(lorenz_curves):
    ax1.plot(lc, color=cmap(step / R_OPT),
             lw=1.8 if step in (0, R_OPT) else 0.6, #TODO: porque este else
             alpha=1.0 if step in (0, R_OPT) else 0.5)

sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, R_OPT))
fig.colorbar(sm, ax=ax1, label="Grover iteration")
ax1.set_xlabel("Sorted state index")
ax1.set_ylabel("Cumulative probability")
ax1.set_title("Lorenz Diagram (approx.)")
ax1.grid(True, alpha=0.3)

#  Panel 2: Success probability 
ax2 = axes[1]
ax2.plot(success_probs, "o-", color="steelblue", markersize=4, label="shots estimate")
ax2.axvline(R_OPT, color="red", linestyle="--", alpha=0.7, label=f"r_opt={R_OPT}")
ax2.set_xlabel("Grover iteration")
ax2.set_ylabel("P( |0...0> )")
ax2.set_title("Success Probability vs Iteration")
ax2.legend()
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("grover_shots.png", dpi=150, bbox_inches="tight")
print("Plot saved -> grover_shots.png")
plt.show()