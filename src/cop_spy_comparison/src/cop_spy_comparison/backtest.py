"""Shared return and cost arithmetic for a quarter of fixed hedge positions."""

import numpy as np

from cop_spy_comparison.comparison import FloatArray
from cop_spy_comparison.config import ComparisonConfig


def quarter_pnl(
    targets: FloatArray,
    includes_cop: FloatArray,
    weights: FloatArray,
    previous_weights: FloatArray,
    config: ComparisonConfig,
) -> tuple[FloatArray, FloatArray]:
    """Return weekly net excess P&L and cumulative explicit costs by policy."""
    weekly_borrow_rate = config.annual_borrow_cost_bps / 10_000 / 52
    borrow_cost = np.maximum(-weights, 0).sum(axis=1) * weekly_borrow_rate
    trading_cost = np.abs(weights - previous_weights).sum(axis=1) * config.trading_cost_bps / 10_000
    net = targets[:, :1] * includes_cop + targets[:, 1:] @ weights.T - borrow_cost
    net[0] -= trading_cost
    return net, trading_cost + borrow_cost * len(targets)
