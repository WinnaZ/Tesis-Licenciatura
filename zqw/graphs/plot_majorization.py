from graphs.grapher import Grapher
from utils.majorization import majorization_persistence


class PlotMajorization(Grapher):
    name = 'majorization'
    """
    Recreates Fig. 1(b) of the majorization paper: success probability p_k and
    relative entropy of coherence Cr(ρ_k) vs iteration step k, for any experiment
    RunHistory.

    Also annotates the first step where the majorization arrow breaks (M(k) < 0).
    """

    def plot(self) -> None:
        import numpy as np
        import matplotlib.pyplot as plt

        rh = self.run_history
        sol_indices = self._target_indices

        states = [rh.initial_state] + [step.final_state for step in rh.steps]
        probs_list = [s.probabilities for s in states]

        steps = list(range(len(probs_list)))

        p_success = [
            float(sum(p[i] for i in sol_indices))
            for p in probs_list
        ]

        def coherence(p: np.ndarray) -> float:
            p = p[p > 0]
            return float(-np.sum(p * np.log2(p)))

        cr_values = [coherence(p) for p in probs_list]

        m_values = [
            majorization_persistence(probs_list[k - 1], probs_list[k])
            for k in range(1, len(probs_list))
        ]
        k_maj = next((k + 1 for k, m in enumerate(m_values) if m < 0), None)

        fig, ax1 = plt.subplots(figsize=(8, 5))
        ax2 = ax1.twinx()

        ax1.plot(steps, p_success, color='steelblue', linewidth=2,
                 marker='o', markersize=6, label=r'$p_k$ (success probability)')
        ax2.plot(steps, cr_values, color='tomato', linewidth=2,
                 marker='s', markersize=6, linestyle='--',
                 label=r'$C_r(\rho_k)$ (coherence, bits)')

        if k_maj is not None:
            ax1.axvline(k_maj, color='gray', linewidth=1, linestyle=':',
                        label=f'arrow breaks at k={k_maj}')

        ax1.set_xlabel('Iteration k', fontsize=16)
        ax1.set_ylabel(r'$p_k$', fontsize=16, color='steelblue')
        ax2.set_ylabel(r'$C_r(\rho_k)$ (bits)', fontsize=16, color='tomato')
        ax1.set_title(
            f'Success Probability & Coherence  —  {self._algo_name}  ({rh.n_qubits} qubits)',
            fontsize=15,
        )
        ax1.set_ylim(0, 1.05)
        ax1.set_xticks(steps)
        ax1.tick_params(labelsize=13)
        ax2.tick_params(labelsize=13)

        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, fontsize=15)

        plt.tight_layout()
        plt.savefig(self._filepath('png'), dpi=150)
        self._show_fullscreen(fig)
