"""The suitability score of the published method (ISJEM, 2026, equation 9).

    S = 0.7 * (I / I_max) + 0.3 * (1 - F_cloud)

It is kept so that results can be compared. The ranking uses the yearly energy instead:
the score does not contain the size of a roof, which differs most within one neighbourhood.
"""

import numpy as np
import numpy.typing as npt

Array = npt.NDArray[np.float64]

SUN_WEIGHT = 0.7


def paper_scores(sunlight: Array, cloud_frequency: Array, sun_weight: float = SUN_WEIGHT) -> Array:
    """A roof without cloud data gets no score."""
    if not len(sunlight):
        return np.zeros(0)
    return sun_weight * sunlight / sunlight.max() + (1 - sun_weight) * (1 - cloud_frequency)


def rank_correlation(first: Array, second: Array) -> float:
    """Spearman correlation, with mean ranks for equal values."""
    ranks = [_ranks(np.asarray(values, dtype=float)) for values in (first, second)]
    if len(first) < 2 or any(np.ptp(rank) == 0 for rank in ranks):
        return float("nan")
    return float(np.corrcoef(ranks[0], ranks[1])[0, 1])


def _ranks(values: Array) -> Array:
    _, group, count = np.unique(values, return_inverse=True, return_counts=True)
    last = np.cumsum(count)
    return np.asarray((last - (count - 1) / 2)[group], dtype=float)
