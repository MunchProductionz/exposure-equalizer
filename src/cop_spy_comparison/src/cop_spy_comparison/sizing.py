"""Construct hedge baskets in the shared reference factor basis."""

import numpy as np

from cop_spy_comparison.comparison import Factor, FloatArray

KNOB_TARGETS = (1.0, 0.0001, 1.0)


def solve_exposures(
    fund_exposures: FloatArray, targets: FloatArray, max_condition_number: float
) -> FloatArray | None:
    """Solve one or more exposure targets after scaling each factor row."""
    row_norms = np.linalg.norm(fund_exposures, axis=1)
    if np.any(row_norms == 0):
        return None
    scaled = fund_exposures / row_norms[:, None]
    try:
        condition = np.linalg.cond(scaled)
        if not np.isfinite(condition) or condition > max_condition_number:
            return None
        return np.linalg.solve(scaled, targets / row_norms[:, None])
    except np.linalg.LinAlgError:
        return None


def pure_factor_weights(
    fund_exposures: FloatArray, max_condition_number: float
) -> FloatArray | None:
    """Return market, yield, and dollar baskets with zero modeled oil beta."""
    targets = np.zeros((4, 3))
    targets[Factor.MARKET:] = np.diag(KNOB_TARGETS)
    weights = solve_exposures(fund_exposures, targets, max_condition_number)
    return None if weights is None else weights.T
