from graphs._lorenz_common import _LorenzGrapher


class PlotLorenzFluctuations(_LorenzGrapher):
    """Standard deviation of the Lorenz curve, sigma[F(k)] vs k/N
    (Vallejos et al., Fig. 3): the universal-vs-non-universal discriminator.

    Same inputs and modes as `avg_lorenz`. A single RunHistory is an ensemble
    of one, so its curve is flat zero.
    """
    name = 'lorenz_fluctuations'
    _SERIES = 'sd'
    _YLABEL = r'$\sigma[F(k)]$'
    _TITLE = 'Lorenz-curve fluctuations'
