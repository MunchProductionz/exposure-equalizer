"""Fit and evaluate quarterly fund hedge policies without look-ahead."""

from bisect import bisect_left
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import IntEnum
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from cop_spy_comparison.config import ComparisonConfig, RateDollarConfig
from cop_spy_comparison.data import (
    Features,
    WeeklyReturn,
    load_daily_series,
    weekly_marks,
    weekly_returns,
)

FRACTIONS = (0.0, 0.5, 1.0)
FloatArray = NDArray[np.float64]


class Factor(IntEnum):
    """Positions of the reference factors in weekly returns and fitted exposures."""

    OIL = 0
    MARKET = 1
    YIELD = 2
    DOLLAR = 3


@dataclass(frozen=True)
class PolicyResult:
    """Held-out exposures and performance for one hedge fraction."""

    fraction: float
    average_weight: float
    worst_week: float
    coefficients: Features
    oil_retention: float | None
    target_suppression: float | None

    @property
    def market_suppression(self) -> float | None:
        """Return suppression for callers of the original market comparison."""
        return self.target_suppression


@dataclass(frozen=True)
class ComparisonResult:
    """The common evaluation period, policy results, and separate peer statistics."""

    first_friday: date
    last_friday: date
    weeks: int
    skipped_quarters: int
    policies: tuple[PolicyResult, ...]
    peer_mean: float
    peer_oil: float


def reference_moves(rows: Sequence[WeeklyReturn]) -> FloatArray:
    """Build the four reference-movement columns in regression order."""
    feature_values: list[Features] = []
    for row in rows:
        feature_values.append(row.features)
    return np.asarray(feature_values, dtype=np.float64)


def fit_exposures(features: FloatArray, targets: FloatArray) -> tuple[FloatArray, bool]:
    """Fit the four exposures with an intercept for each target column."""
    design = np.column_stack((np.ones(len(features)), features))
    coefficients, _, rank, _ = np.linalg.lstsq(design, targets, rcond=None)
    return coefficients[1:], bool(rank == design.shape[1])


def _tradable_returns(rows: Sequence[WeeklyReturn]) -> FloatArray:
    """Build the COP and selected fund excess-return columns."""
    returns: list[tuple[float, float]] = []
    for row in rows:
        returns.append((row.cop_excess, row.hedge_excess))
    return np.asarray(returns, dtype=np.float64)


def quarter_start(day: date) -> date:
    """Return the first day of the calendar quarter containing a date."""
    return date(day.year, 1 + 3 * ((day.month - 1) // 3), 1)


def quarter_windows(
    rows: Sequence[WeeklyReturn], lookback_years: int
) -> Iterator[tuple[slice, slice]]:
    """Yield training and test slices for chronological rows with a full lookback."""
    if not rows:
        return
    dates = tuple(row.friday for row in rows)
    first_friday = dates[0]
    indices_by_quarter: dict[date, list[int]] = {}
    for index, day in enumerate(dates):
        indices_by_quarter.setdefault(quarter_start(day), []).append(index)

    for start, indices in indices_by_quarter.items():
        if start.year - lookback_years < first_friday.year:
            continue
        lookback_start = start.replace(year=start.year - lookback_years)
        first_expected = lookback_start + timedelta(days=(4 - lookback_start.weekday()) % 7)
        if first_friday <= first_expected:
            test_start = indices[0]
            yield slice(bisect_left(dates, lookback_start), test_start), slice(
                test_start, indices[-1] + 1
            )


def signed_ratio(numerator: float, baseline: float, floor: float) -> float | None:
    """Return a signed relative exposure when its baseline is usable."""
    if abs(baseline) <= floor:
        return None
    return numerator / baseline


def exposure_suppression(hedged: float, baseline: float, floor: float) -> float | None:
    """Measure the reduction in absolute target exposure."""
    if abs(baseline) <= floor:
        return None
    return 1 - abs(hedged) / abs(baseline)


market_suppression = exposure_suppression


def evaluate_policies(
    rows: list[WeeklyReturn],
    config: ComparisonConfig,
    *,
    target: Factor = Factor.MARKET,
) -> ComparisonResult:
    """Size from past quarters and refit all policies on common held-out weeks."""
    if not rows:
        raise ValueError("no weekly returns")
    rows = sorted(rows, key=lambda row: row.friday)
    features = reference_moves(rows)
    tradable_returns = _tradable_returns(rows)
    held_rows: list[WeeklyReturn] = []
    quarterly_pnl: list[FloatArray] = []
    fractions = np.asarray(FRACTIONS)
    previous_weights = np.zeros(len(FRACTIONS))
    weight_sum = np.zeros(len(FRACTIONS))
    trading_rate = config.trading_cost_bps / 10_000
    weekly_borrow_rate = config.annual_borrow_cost_bps / 10_000 / 52
    skipped = 0
    for training, test in quarter_windows(rows, config.lookback_years):
        if len(features[training]) < 5:
            skipped += 1
            continue
        exposures, full_rank = fit_exposures(features[training], tradable_returns[training])
        cop_target, fund_target = exposures[target]
        if not full_rank or abs(fund_target) <= config.coefficient_floor:
            skipped += 1
            continue

        weights = -fractions * cop_target / fund_target
        test_returns = tradable_returns[test]
        borrow_cost = np.maximum(-weights, 0) * weekly_borrow_rate
        net_pnl = test_returns[:, :1] + test_returns[:, 1:] * weights - borrow_cost
        net_pnl[0] -= np.abs(weights - previous_weights) * trading_rate
        quarterly_pnl.append(net_pnl)
        weight_sum += weights * len(test_returns)
        previous_weights = weights
        held_rows.extend(rows[test])

    if not held_rows:
        raise ValueError("no eligible held-out weeks after the full lookback")

    pnl = np.concatenate(quarterly_pnl, axis=0)
    peer_returns: list[float] = []
    for row in held_rows:
        peer_returns.append(row.peer_spread)
    targets = np.column_stack((pnl, peer_returns))
    exposures, full_rank = fit_exposures(reference_moves(held_rows), targets)
    if not full_rank:
        raise ValueError("held-out exposure regression lacks full rank")

    baseline_oil = float(exposures[Factor.OIL, 0])
    baseline_target = float(exposures[target, 0])
    worst_weeks = pnl.min(axis=0)
    policies: list[PolicyResult] = []
    for column, fraction in enumerate(FRACTIONS):
        oil, market, yields, dollar = map(float, exposures[:, column])
        policies.append(
            PolicyResult(
                fraction,
                float(weight_sum[column] / len(held_rows)),
                float(worst_weeks[column]),
                (oil, market, yields, dollar),
                signed_ratio(oil, baseline_oil, config.coefficient_floor),
                exposure_suppression(
                    float(exposures[target, column]), baseline_target, config.coefficient_floor
                ),
            )
        )
    return ComparisonResult(
        held_rows[0].friday,
        held_rows[-1].friday,
        len(held_rows),
        skipped,
        tuple(policies),
        sum(peer_returns) / len(held_rows),
        float(exposures[Factor.OIL, -1]),
    )


def run_comparison(input_dir: Path, config: ComparisonConfig) -> ComparisonResult:
    """Load local series and evaluate the configured comparison."""
    series = load_daily_series(input_dir, config)
    marks = weekly_marks(series)
    rows = weekly_returns(marks, config)
    return evaluate_policies(rows, config)


def run_rate_dollar_comparison(
    input_dir: Path, config: ComparisonConfig, settings: RateDollarConfig
) -> tuple[ComparisonResult, ComparisonResult]:
    """Compare yield and dollar hedges using one shared weekly input calendar."""
    symbols = (settings.ief_symbol, settings.uup_symbol)
    series = load_daily_series(input_dir, config, fund_symbols=symbols)
    marks = weekly_marks(series)
    yield_rows = weekly_returns(marks, config, hedge_symbol=settings.ief_symbol)
    dollar_rows = weekly_returns(marks, config, hedge_symbol=settings.uup_symbol)
    return (
        evaluate_policies(yield_rows, config, target=Factor.YIELD),
        evaluate_policies(dollar_rows, config, target=Factor.DOLLAR),
    )
