from graphs._lorenz_common import _LorenzGrapher


class PlotAvgLorenz(_LorenzGrapher):
    """Average Lorenz curve <F(k)> vs k/N (Vallejos et al., Fig. 2).

    One MajorizationStats -> the asymptotic (last recorded) curve, or every
    recorded step with step=all. A list of them -> one asymptotic curve per
    family, overlaid. A bare RunHistory works too (its own Lorenz curves).
    """
    name = 'avg_lorenz'
    _SERIES = 'avg'
    _YLABEL = r'$\langle F(k) \rangle$'
    _TITLE = 'Average Lorenz curve'
