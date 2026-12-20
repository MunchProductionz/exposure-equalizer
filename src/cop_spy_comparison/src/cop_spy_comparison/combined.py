"""Evaluate individual and combined hedges on a common walk-forward calendar."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np

from cop_spy_comparison.comparison import (
    Factor,
    FloatArray,
    exposure_suppression,
    fit_exposures,
    quarter_windows,
    reference_moves,
    signed_ratio,
)
from cop_spy_comparison.config import CombinedConfig, ComparisonConfig
from cop_spy_comparison.data import (
    Features,
    WeeklyReturn,
    load_daily_series,
    read_series,
    weekly_marks,
    weekly_returns,
)
from cop_spy_comparison.sizing import KNOB_TARGETS, pure_factor_weights, solve_exposures


@dataclass(frozen=True)
class CombinedPolicyResult:
    """Retrospective performance and holdings for one hedge policy."""

    name: str
    average_weights: tuple[float, ...]
    max_gross: float
    oil_retention: float | None
    unwanted_risk: float
    risk_reduction: float | None
    residual_volatility: float
    worst_week: float
    coefficients: Features
    cumulative_cost: float


@dataclass(frozen=True)
class KnobResult:
    """Held-out coefficients and costs for a normalized standalone knob."""

    name: str
    coefficients: Features
    cumulative_cost: float


@dataclass(frozen=True)
class CombinedResult:
    """The shared held-out period and its policy results."""

    first_friday: date
    last_friday: date
    weeks: int
    skipped_quarters: int
    symbols: tuple[str, ...]
    policies: tuple[CombinedPolicyResult, ...]
    knobs: tuple[KnobResult, ...]
    held_out_fridays: tuple[date, ...]


def hedge_weights(
    exposures: FloatArray, coefficient_floor: float, max_condition_number: float
) -> FloatArray | None:
    """Return nine policy weights when the quarterly exposures are usable."""
    unwanted = exposures[Factor.MARKET : Factor.DOLLAR + 1]
    fund_exposures = unwanted[:, 1:]
    individual_targets = np.diag(fund_exposures)
    if np.any(np.abs(individual_targets) <= coefficient_floor):
        return None
    combined = solve_exposures(fund_exposures, -unwanted[:, :1], max_condition_number)
    if combined is None:
        return None
    weights = np.zeros((9, 3), dtype=np.float64)
    for index in range(3):
        full_weight = -unwanted[index, 0] / individual_targets[index]
        weights[1 + 2 * index, index] = full_weight / 2
        weights[2 + 2 * index, index] = full_weight
    weights[7] = combined[:, 0] / 2
    weights[8] = combined[:, 0]
    return weights


def extend_with_pure_policies(
    exposures: FloatArray, baseline_weights: FloatArray, max_condition_number: float
) -> FloatArray | None:
    """Append oil-constrained COP policies and matched standalone comparisons."""
    fund_exposures = exposures[:, 1:]
    pure = pure_factor_weights(fund_exposures, max_condition_number)
    if pure is None:
        return None
    target_units = np.asarray(KNOB_TARGETS)
    full = pure * (-exposures[Factor.MARKET:, :1] / target_units[:, None])
    combined = full.sum(axis=0)
    cop_weights = np.empty((8, 4))
    cop_weights[0:6:2] = full / 2
    cop_weights[1:6:2] = full
    cop_weights[6] = combined / 2
    cop_weights[7] = combined
    raw = np.diag(target_units / np.diag(fund_exposures[Factor.MARKET:, :3]))
    return np.vstack((
        np.pad(baseline_weights, ((0, 0), (0, 1))),
        cop_weights,
        np.pad(raw, ((0, 0), (0, 1))),
        pure,
    ))


def annualized_unwanted_risk(features: FloatArray, coefficients: FloatArray) -> FloatArray:
    """Annualize the volatility of summed unwanted contributions per policy column."""
    contributions = features[:, Factor.MARKET:] @ coefficients[Factor.MARKET:]
    return contributions.std(axis=0, ddof=1) * np.sqrt(52)


def evaluate_combined(
    rows: list[WeeklyReturn],
    fund_returns: FloatArray,
    config: ComparisonConfig,
    settings: CombinedConfig,
    symbols: tuple[str, ...],
) -> CombinedResult:
    """Fit past-quarter weights and evaluate all policies on the same weeks."""
    if len(symbols) not in (3, 4) or not rows or fund_returns.shape != (len(rows), len(symbols)):
        raise ValueError("expected weekly returns for three funds and an optional oil fund")
    compare_pure = len(symbols) == 4
    names = ["Unhedged"]
    for symbol in symbols[:3]:
        names.extend((f"{symbol} half", f"{symbol} full"))
    names.extend(("Combined half", "Combined full"))
    knob_names: list[str] = []
    if compare_pure:
        for symbol in symbols[:3]:
            names.extend((f"Pure {symbol} half", f"Pure {symbol} full"))
        names.extend(("Pure combined half", "Pure combined full"))
        for style in ("Raw", "Pure"):
            for symbol in symbols[:3]:
                knob_names.append(f"{style} {symbol}")
    includes_cop = np.r_[np.ones(len(names)), np.zeros(len(knob_names))]
    order = sorted(range(len(rows)), key=lambda index: rows[index].friday)
    sorted_rows: list[WeeklyReturn] = []
    cop_returns: list[float] = []
    for index in order:
        sorted_rows.append(rows[index])
        cop_returns.append(rows[index].cop_excess)
    targets = np.column_stack((cop_returns, fund_returns[order]))
    features = reference_moves(sorted_rows)
    held_rows: list[WeeklyReturn] = []
    quarterly_pnl: list[FloatArray] = []
    previous_weights = np.zeros((len(includes_cop), len(symbols)))
    weight_sum = np.zeros_like(previous_weights)
    max_gross = np.zeros(len(includes_cop))
    cumulative_cost = np.zeros(len(includes_cop))
    trading_rate = config.trading_cost_bps / 10_000
    weekly_borrow_rate = config.annual_borrow_cost_bps / 10_000 / 52
    skipped = 0
    for training, test in quarter_windows(sorted_rows, config.lookback_years):
        if len(features[training]) < 5:
            skipped += 1
            continue
        exposures, full_rank = fit_exposures(features[training], targets[training])
        if not full_rank:
            skipped += 1
            continue
        weights = hedge_weights(
            exposures[:, :4], config.coefficient_floor, settings.max_condition_number
        )
        if weights is None:
            skipped += 1
            continue
        if compare_pure:
            weights = extend_with_pure_policies(exposures, weights, settings.max_condition_number)
            if weights is None:
                raise ValueError(
                    f"pure-factor matrix is ill-conditioned for the quarter starting near "
                    f"{sorted_rows[test.start].friday}; cannot compare on the existing held-out weeks"
                )
        test_targets = targets[test]
        borrow_cost = np.maximum(-weights, 0).sum(axis=1) * weekly_borrow_rate
        trading_cost = np.abs(weights - previous_weights).sum(axis=1) * trading_rate
        net_pnl = test_targets[:, :1] * includes_cop + test_targets[:, 1:] @ weights.T - borrow_cost
        net_pnl[0] -= trading_cost
        cumulative_cost += trading_cost + borrow_cost * len(test_targets)
        quarterly_pnl.append(net_pnl)
        weight_sum += weights * len(test_targets)
        max_gross = np.maximum(max_gross, np.abs(weights).sum(axis=1))
        previous_weights = weights
        held_rows.extend(sorted_rows[test])
    if not held_rows:
        raise ValueError("no eligible held-out weeks after the full lookback")
    pnl = np.concatenate(quarterly_pnl, axis=0)
    features = reference_moves(held_rows)
    exposures, full_rank = fit_exposures(features, pnl)
    if not full_rank:
        raise ValueError("held-out exposure regression lacks full rank")
    risks = annualized_unwanted_risk(features, exposures)
    residuals = pnl - features @ exposures
    residual_volatility = residuals.std(axis=0, ddof=1) * np.sqrt(52)
    baseline_oil = float(exposures[Factor.OIL, 0])
    baseline_risk = float(risks[0])
    policies: list[CombinedPolicyResult] = []
    for column, name in enumerate(names):
        average = weight_sum[column] / len(held_rows)
        risk = float(risks[column])
        policies.append(
            CombinedPolicyResult(
                name,
                tuple(map(float, average)),
                float(max_gross[column]),
                signed_ratio(float(exposures[Factor.OIL, column]), baseline_oil, config.coefficient_floor),
                risk,
                exposure_suppression(risk, baseline_risk, config.coefficient_floor),
                float(residual_volatility[column]),
                float(pnl[:, column].min()),
                tuple(map(float, exposures[:, column])),
                float(cumulative_cost[column]),
            )
        )
    knobs: list[KnobResult] = []
    for column, name in enumerate(knob_names, start=len(names)):
        knobs.append(KnobResult(
            name, tuple(map(float, exposures[:, column])), float(cumulative_cost[column])
        ))
    return CombinedResult(
        held_rows[0].friday,
        held_rows[-1].friday,
        len(held_rows),
        skipped,
        symbols,
        tuple(policies),
        tuple(knobs),
        tuple(row.friday for row in held_rows),
    )


def run_combined_comparison(
    input_dir: Path, config: ComparisonConfig, settings: CombinedConfig, *, oil_symbol: str | None = None
) -> CombinedResult:
    """Load the three funds on one complete weekly calendar and compare policies."""
    if config.rate_dollar is None:
        raise ValueError("missing rate_dollar configuration")
    symbols = (config.spy_symbol, config.rate_dollar.ief_symbol, config.rate_dollar.uup_symbol)
    series = load_daily_series(input_dir, config, fund_symbols=symbols)
    marks = weekly_marks(series)
    if oil_symbol is not None:
        series[oil_symbol] = read_series(
            input_dir / "yahoo" / f"{oil_symbol}.csv", "adjusted_close", positive=True
        )
        oil_marks = weekly_marks(series)
        if len(oil_marks) != len(marks):
            raise ValueError("oil fund data does not cover the existing weekly calendar")
        for baseline, with_oil in zip(marks, oil_marks, strict=True):
            values = with_oil.values.copy()
            del values[oil_symbol]
            if baseline.friday != with_oil.friday or baseline.values != values:
                raise ValueError(f"oil fund data changes the existing weekly mark on {baseline.friday}")
        marks = oil_marks
        symbols += (oil_symbol,)
    rows = weekly_returns(marks, config, hedge_symbol=symbols[0])
    fund_returns: list[list[float]] = []
    for symbol in symbols:
        excess_returns: list[float] = []
        for row in weekly_returns(marks, config, hedge_symbol=symbol):
            excess_returns.append(row.hedge_excess)
        fund_returns.append(excess_returns)
    return evaluate_combined(rows, np.asarray(fund_returns).T, config, settings, symbols)
