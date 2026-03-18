"""
Grover's Algorithm — Majorization Analysis
n=10 qubits, N=1024 states, target |0...0>
Saves: grover_majorization.png (same folder as this script)
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.cm as cm
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

# Parameters 
N_QUBITS = 10
N_STATES = 2 ** N_QUBITS                           # 1024
R_OPT    = round((np.pi / 4) * np.sqrt(N_STATES))  # 25
TARGET   = 0                                        # |0...0> is index 0

print(f"n={N_QUBITS} | N={N_STATES} states | r_opt={R_OPT} iterations")


# Circuit builders 
def append_oracle(qc, n):
    """Phase flip on |0...0>. X^n -> MCZ -> X^n."""
    qc.x(range(n))
    qc.h(n - 1)
    qc.mcx(list(range(n - 1)), n - 1)
    qc.h(n - 1)
    qc.x(range(n))

def append_diffuser(qc, n):
    """Inversion about average: 2|s><s| - I."""
    qc.h(range(n))
    qc.x(range(n))
    qc.h(n - 1)
    qc.mcx(list(range(n - 1)), n - 1)
    qc.h(n - 1)
    qc.x(range(n))
    qc.h(range(n))

def build_circuit(n, r_opt):
    qc = QuantumCircuit(n)
    qc.h(range(n))
    qc.save_statevector(label="step_0")
    for step in range(1, r_opt + 1):
        append_oracle(qc, n)
        append_diffuser(qc, n)
        qc.save_statevector(label=f"step_{step}")
    return qc


# Simulate
print("Building and running circuit (this may take ~30s)...")
result = AerSimulator(method="statevector").run(build_circuit(N_QUBITS, R_OPT)).result()
print("Done.\n")


# Extract data + print per-step results 
lorenz_curves = []
success_probs = []

print(f"{'Step':>5}  {'P(|0...0>)':>12}  {'max_prob':>10}")
print("-" * 35)
for step in range(R_OPT + 1):
    sv       = np.array(result.data()[f"step_{step}"])
    probs    = np.abs(sv) ** 2
    sp       = np.sort(probs)[::-1]
    lc       = np.cumsum(sp)
    p_target = float(probs[TARGET])
    lorenz_curves.append(lc)
    success_probs.append(p_target)
    print(f"{step:>5}  {p_target:>12.6f}  {sp[0]:>10.6f}")


# Majorization check 
ok = sum(
    np.all(lorenz_curves[m] <= lorenz_curves[m + 1] + 1e-10)
    for m in range(R_OPT)
)
print(f"\nMajorization holds: {ok}/{R_OPT} transitions")


# Plot 
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
fig.suptitle(f"Grover Majorization  |  n={N_QUBITS}, N={N_STATES}, r_opt={R_OPT}",
             fontsize=13)

# Lorenz diagram  TODO: fix this diagram
cmap = cm.plasma
for step, lc in enumerate(lorenz_curves):
    ax1.plot(lc, color=cmap(step / R_OPT),
             lw=1.8 if step in (0, R_OPT),
             alpha=1.0 if step in (0, R_OPT))

sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, R_OPT))
fig.colorbar(sm, ax=ax1, label="Grover iteration")
ax1.set_xlabel("Sorted state index")
ax1.set_ylabel("Cumulative probability")
ax1.set_title("Lorenz Diagram (majorization arrow)")
ax1.grid(True, alpha=0.3)

# Success probability
ax2.plot(success_probs, "o-", color="steelblue", markersize=4)
ax2.axvline(R_OPT, color="red", linestyle="--", alpha=0.7, label=f"r_opt={R_OPT}")
ax2.set_xlabel("Grover iteration")
ax2.set_ylabel("P( |0...0> )")
ax2.set_title("Success Probability vs Iteration")
ax2.legend()
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("grover_majorization.png", dpi=150, bbox_inches="tight")
print("Plot saved -> grover_majorization.png")
plt.show()