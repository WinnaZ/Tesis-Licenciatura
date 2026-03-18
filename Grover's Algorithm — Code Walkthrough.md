# Grover's Algorithm — Code Walkthrough
### `grover_majorization.py` (Statevector version)

---

## Section 1 — Imports

```python
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.cm as cm
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
```

The first three are standard Python libraries for math and plotting.

**`QuantumCircuit`** is the core Qiskit object. It describes a quantum circuit as a list of instructions — "apply this gate to qubit 2, then this gate to qubits 3 and 5, then measure". It does not run anything by itself, it just *describes* what to do.

**`AerSimulator`** is the thing that actually executes that description on your classical computer. Aer is Qiskit's simulation backend — it takes a `QuantumCircuit` and calculates what a real quantum computer would produce. Without this you would need actual quantum hardware.

---

## Section 2 — Parameters

```python
N_QUBITS = 10
N_STATES = 2 ** N_QUBITS                           # 1024
R_OPT    = round((np.pi / 4) * np.sqrt(N_STATES))  # 25
TARGET   = 0
```

**`N_STATES = 2**10`** — a 10-qubit system has 2¹⁰ = 1024 possible basis states. This is the database size N from the paper.

**`R_OPT`** is the optimal number of Grover iterations before measuring. It comes from the paper's formula:

```
r_opt = floor( π/4 · √N )
```

### Why this formula?

The entire quantum state can be thought of as a vector in a 2D plane:
- One axis: the target state |0...0⟩
- Other axis: all 1023 non-target states averaged together

At the start (after the Hadamard), the vector points almost entirely toward "everything else" — P(target) = 1/1024 ≈ 0.001.

Each Grover iteration **rotates that vector by a fixed angle θ** toward the target:

```
θ = 2 · arcsin(1/√N)
```

For N=1024 that is about 3.58° per iteration. You need to rotate roughly 90° total to point at the target, so:

```
r_opt ≈ 90° / θ  =  (π/2) / (2/√N)  =  (π/4) · √N
```

For N=1024: `round(π/4 · 32) = round(25.13) = 25`

**Why stop at exactly r_opt?** Because you are rotating — go past 90° and you start moving *away* from the target again. r_opt is the sweet spot where you are closest to the target before overshooting.

**`TARGET = 0`** — the target state |0...0⟩ corresponds to index 0 in the statevector array (all bits zero = binary 0).

---

## Section 3 — The Oracle

```python
def append_oracle(qc, n):
    qc.x(range(n))
    qc.h(n - 1)
    qc.mcx(list(range(n - 1)), n - 1)
    qc.h(n - 1)
    qc.x(range(n))
```

### What it needs to implement

The oracle implements the transformation from the paper:

```
U_y0 = I - 2|0...0⟩⟨0...0|
```

In plain terms:
```
U_y0 |x⟩ = -|x⟩   if x = |0...0⟩
U_y0 |x⟩ =  |x⟩   if x ≠ |0...0⟩
```

It flips the phase (sign) of the target state and leaves everything else alone. This phase flip is invisible if you measure immediately — a -1 amplitude gives the same probability as +1 since you square it. Its power comes from *interfering* with the diffuser in the next step, which is what concentrates probability onto the target.

### Why not flip the phase directly?

There is no single quantum gate that says "if you are |0...0⟩, flip your sign". You have to build it from available gates using a three-step trick.

### Step 1 — Remap the problem

```python
qc.x(range(n))
```

`x` is the quantum NOT gate — flips |0⟩ to |1⟩ and |1⟩ to |0⟩. Applying it to all n qubits maps:

```
|0000000000⟩  →  |1111111111⟩
|0000000001⟩  →  |1111111110⟩
...and so on
```

There is a gate that flips the phase of |1...1⟩ specifically. We do not have one for |0...0⟩, so we temporarily transform |0...0⟩ into |1...1⟩ to use it, then transform back.

### Step 2 — Flip the phase of |1...1⟩ using phase kickback

```python
qc.h(n - 1)
qc.mcx(list(range(n - 1)), n - 1)
qc.h(n - 1)
```

This three-line block is a standard trick called **phase kickback**. It turns a multi-controlled NOT (MCX) into a multi-controlled Z (MCZ).

**`mcx`** is the multi-controlled X gate: it flips the last qubit (qubit n-1) only if **all** other n-1 qubits are |1⟩. So it only fires on |1...1⟩.

The `h` gates on qubit n-1 before and after convert that flip into a phase flip via the identity:

```
H · X · H  =  Z
```

Z maps |1⟩ → -|1⟩. So together this block puts a -1 on any state where all qubits are |1⟩ — which right now is only our remapped target.

### Step 3 — Remap back

```python
qc.x(range(n))
```

Same X gates again. They undo the remapping from Step 1. The phase flip on |1...1⟩ gets carried back to |0...0⟩.

### Full picture

```
original state → flip all bits → flip phase of |1...1⟩ → flip all bits back
```

Net effect: only |0...0⟩ picked up a -1. Every other state is unchanged. That is exactly U_y0 from the paper.

---

## Section 4 — The Diffuser

```python
def append_diffuser(qc, n):
    qc.h(range(n))
    qc.x(range(n))
    qc.h(n - 1)
    qc.mcx(list(range(n - 1)), n - 1)
    qc.h(n - 1)
    qc.x(range(n))
    qc.h(range(n))
```

### What it needs to implement

The diffuser implements:

```
U_s = 2|s⟩⟨s| - I
```

Where `|s⟩` is the uniform superposition (all 1024 states equally weighted). This is called **inversion about the average** — it reflects all amplitudes around their mean value. States above the mean get pushed down, states below the mean get pushed up.

After the oracle, the target amplitude is negative (below the mean). The diffuser sees this and pushes it *further up* — amplifying it. All other states were slightly above the mean and get pushed down slightly. This is what concentrates probability onto the target step by step.

### How it is built

It uses the exact same phase kickback trick as the oracle, but sandwiched between Hadamard layers:

```python
qc.h(range(n))    # rotate: uniform superposition basis → computational basis
qc.x(range(n))    # remap |0...0⟩ → |1...1⟩  (same trick as oracle)
qc.h(n - 1)       #
qc.mcx(...)       # phase kickback: flip sign of |1...1⟩ = |s⟩ in new basis
qc.h(n - 1)       #
qc.x(range(n))    # remap back
qc.h(range(n))    # rotate back to original basis
```

The outer H gates are what change this from "flip the target" (oracle) to "flip the uniform superposition" (diffuser). Mathematically, H conjugates the operation from the computational basis to the Hadamard basis where |s⟩ lives.

### Oracle vs Diffuser — the key difference

| | Oracle | Diffuser |
|---|---|---|
| Flips phase of | Target state \|0...0⟩ | Uniform superposition \|s⟩ |
| Outer H gates | No | Yes |
| Effect | Marks the target | Amplifies the marked state |

Together, one oracle + one diffuser = one Grover iteration = one rotation of θ toward the target.

---

## Section 5 — Building the Full Circuit

```python
def build_circuit(n, r_opt):
    qc = QuantumCircuit(n)
    qc.h(range(n))
    qc.save_statevector(label="step_0")
    for step in range(1, r_opt + 1):
        append_oracle(qc, n)
        append_diffuser(qc, n)
        qc.save_statevector(label=f"step_{step}")
    return qc
```

**`QuantumCircuit(n)`** — creates an empty circuit with n qubits.

**`qc.h(range(n))`** — applies the Hadamard gate to all n qubits. This creates the uniform superposition |s⟩ where every state has equal probability 1/1024. This is the starting point the paper requires — it is the *least element* of the majorization ordering.

**`qc.save_statevector(label="step_0")`** — this is a special Aer instruction (not a real quantum gate) that tells the simulator to save a snapshot of the full statevector at this point in the circuit. We give it a label so we can retrieve it later by name. This is how we get exact probabilities at every step without running separate circuits.

**The loop** — runs r_opt=25 times. Each iteration appends one oracle + one diffuser (one full Grover kernel), then saves another snapshot.

**Why a single circuit?** One circuit with 26 snapshots is much faster than 26 separate circuits. The gates only get compiled once.

---

## Section 6 — Running the Simulation

```python
result = AerSimulator(method="statevector").run(build_circuit(N_QUBITS, R_OPT)).result()
```

**`AerSimulator(method="statevector")`** — creates the simulator configured to track the full statevector exactly. No sampling, no noise — pure linear algebra.

**`.run(...)`** — sends the circuit to the simulator. Returns a job object.

**`.result()`** — blocks until the job finishes and returns the result object containing all 26 saved snapshots.

---

## Section 7 — Extracting Data

```python
for step in range(R_OPT + 1):
    sv       = np.array(result.data()[f"step_{step}"])
    probs    = np.abs(sv) ** 2
    sp       = np.sort(probs)[::-1]
    lc       = np.cumsum(sp)
    p_target = float(probs[TARGET])
    lorenz_curves.append(lc)
    success_probs.append(p_target)
```

**`result.data()[f"step_{step}"]`** — retrieves the saved statevector snapshot for this step by its label. Returns a complex array of 1024 amplitudes.

**`np.abs(sv) ** 2`** — converts complex amplitudes to probabilities. In quantum mechanics, probability = |amplitude|². This gives a real array of 1024 values that sum to 1.

**`np.sort(probs)[::-1]`** — sorts probabilities in descending order. This is the `[p[x]]` notation from the paper — the sorted probability vector that majorization theory operates on.

**`np.cumsum(sp)`** — computes the cumulative sum of the sorted probabilities. This is the **Lorenz curve** — each point is the sum of the k largest probabilities. Used directly to check majorization and draw the Lorenz diagram.

**`probs[TARGET]`** — reads the probability of state |0...0⟩ specifically. Since TARGET=0, this is just the first element of the probability array.

---

## Section 8 — Majorization Check

```python
ok = sum(
    np.all(lorenz_curves[m] <= lorenz_curves[m + 1] + 1e-10)
    for m in range(R_OPT)
)
```

This verifies the main theorem from Latorre & Martín-Delgado (2001):

```
[p_m] ≺ [p_{m+1}]   for all m = 0, 1, ..., M-2
```

Translated to code: for every consecutive pair of steps, every partial sum of the earlier Lorenz curve must be ≤ the corresponding partial sum of the later one.

**`np.all(...)`** — checks that this holds for all 1024 positions simultaneously.

**`+ 1e-10`** — a tiny numerical tolerance to absorb floating point rounding errors. Without this, steps that are mathematically equal might register as violations.

**`sum(...)`** — counts how many of the 25 transitions satisfy majorization. The statevector version always gives 25/25.

---

## Section 9 — Plotting

```python
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
```

Creates one figure with two side-by-side panels.

### Lorenz diagram

```python
for step, lc in enumerate(lorenz_curves):
    ax1.plot(lc, color=cmap(step / R_OPT), ...)
```

Plots all 26 Lorenz curves on the same axes. The color goes from dark (step 0) to bright (step 25) using the plasma colormap — this makes the majorization arrow visually obvious. Each curve is strictly above the previous one, which is the graphical signature of majorization.

### Success probability

```python
ax2.plot(success_probs, "o-", color="steelblue", markersize=4)
ax2.axvline(R_OPT, color="red", linestyle="--", ...)
```

Plots P(|0...0⟩) at each step. The red dashed line marks r_opt=25 — the theoretical optimum. The curve should peak exactly there.

---

## Why the Papers Matter

Running Grover finds the answer. The papers ask a deeper question: **why does it work?**

**Latorre & Martín-Delgado (2001)** showed there is a hidden organizing principle: majorization. At every single step, the probability distribution becomes strictly more concentrated than the previous step. The algorithm is not randomly stumbling toward the answer — it is doing something provably ordered and monotonic. This code verifies that numerically.

**Shi et al. (2017)** asked what quantum resource is consumed to achieve this. Their answer is quantum coherence — the success probability is directly tied to how much coherence gets depleted at each step.

Your code does more than demonstrate that Grover finds the answer. It numerically verifies the structural property that makes it work — and the shots version shows how that structure degrades under realistic measurement conditions.

---
