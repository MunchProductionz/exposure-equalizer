"""Calibrate credit, inflation compensation, and volatility on a seven-driver basis."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from cop_spy_comparison.backtest import quarter_pnl
from cop_spy_comparison.combined import annualized_unwanted_risk
from cop_spy_comparison.comparison import (
    Factor,
    FloatArray,
    exposure_suppression,
    fit_exposures,
    quarter_windows,
    reference_moves,
    signed_ratio,
)
from cop_spy_comparison.config import ComparisonConfig, MacroFactorConfig
from cop_spy_comparison.data import (
    WeeklyReturn,
    load_daily_series,
    read_series,
    weekly_marks,
    weekly_returns,
)
from cop_spy_comparison.sizing import pure_factor_weights, solve_exposures

MACRO_NAMES = ("Credit", "Inflation", "Volatility")
MACRO_UNITS = (0.0001, 0.0001, 0.01)
DRIVER_UNITS = (0.01, 1.0, 0.0001, 1.0, *MACRO_UNITS)
ALL_SIX_POLICY = "Pure all six"


@dataclass(frozen=True)
class MacroInputs:
    """One aligned set of weekly marks, added driver changes, and fund excess returns."""

    rows: list[WeeklyReturn]
    macro_moves: FloatArray
    fund_returns: FloatArray


@dataclass(frozen=True)
class MacroPolicyResult:
    """Held-out COP exposures, attribution, and implementation costs."""

    name: str
    coefficients: tuple[float, ...]
    oil_retention: float | None
    unwanted_risk: float
    risk_reduction: float | None
    residual_volatility: float
    worst_week: float
    max_gross: float
    costs: float
    gross_cap: float | None


@dataclass(frozen=True)
class MacroKnobResult:
    """Held-out exposure and costs for a standalone unit of a macro knob."""

    name: str
    coefficients: tuple[float, ...]
    off_target_risk: float
    max_gross: float
    costs: float
    last_weights: tuple[float, ...]


@dataclass(frozen=True)
class MacroResult:
    """Overview of one shared out-of-sample macro comparison."""

    fridays: tuple[date, ...]
    skipped_fridays: tuple[date, ...]
    last_quarter_friday: date
    symbols: tuple[str, ...]
    policies: tuple[MacroPolicyResult, ...]
    knobs: tuple[MacroKnobResult, ...]
    typical_moves: tuple[float, ...]


def load_macro_inputs(
    input_dir: Path, config: ComparisonConfig, settings: MacroFactorConfig, symbols: tuple[str, ...]
) -> MacroInputs:
    """Read the seven fund histories and benchmark changes on common weekly marks."""
    series = load_daily_series(input_dir, config, fund_symbols=symbols)
    for reference in settings.references:
        series[reference] = read_series(
            input_dir / "fred" / f"{reference}.csv", "value",
            positive=reference == settings.volatility_series,
        )
    marks = weekly_marks(series)
    rows = weekly_returns(marks, config, hedge_symbol=symbols[0])
    fund_returns: list[FloatArray] = []
    for symbol in symbols:
        fund_rows = weekly_returns(marks, config, hedge_symbol=symbol)
        fund_returns.append(np.fromiter((row.hedge_excess for row in fund_rows), dtype=np.float64))
    moves: list[tuple[float, float, float]] = []
    for previous, current in zip(marks, marks[1:]):
        if current.friday - previous.friday == timedelta(days=7):
            before, after = previous.values, current.values
            moves.append((
                (after[settings.credit_series] - before[settings.credit_series]) * 100,
                (after[settings.inflation_series] - before[settings.inflation_series]) * 100,
                after[settings.volatility_series] - before[settings.volatility_series],
            ))
    return MacroInputs(rows, np.asarray(moves), np.column_stack(fund_returns))


def macro_weights(
    exposures: FloatArray, legacy: FloatArray, coefficient_floor: float, condition_limit: float
) -> tuple[FloatArray, FloatArray] | None:
    """Build normalized anchor and pure baskets, then size the COP add-ons."""
    funds = exposures[:, 1:]
    pure = solve_exposures(funds, np.diag(DRIVER_UNITS), condition_limit)
    if pure is None or abs(funds[Factor.YIELD, 1]) <= coefficient_floor:
        return None
    legacy_factors = pure_factor_weights(legacy[:, 1:], condition_limit)
    if legacy_factors is None:
        return None
    anchors = np.zeros((3, 7))
    anchors[:, 4:] = np.eye(3)
    anchors[1, 1] = -funds[Factor.YIELD, 5] / funds[Factor.YIELD, 1]
    anchor_betas = np.diag(funds[4:] @ anchors.T)
    if np.any(np.abs(anchor_betas) <= coefficient_floor):
        return None
    macro_units = np.asarray(MACRO_UNITS)
    raw_knobs = anchors * (macro_units / anchor_betas)[:, None]
    pure_knobs = pure[:, 4:].T
    macro_scaling = (-exposures[4:, 0] / macro_units)[:, None]
    raw_hedges = raw_knobs * macro_scaling
    pure_hedges = pure_knobs * macro_scaling
    legacy_full = (-legacy[Factor.MARKET:, 0] / np.asarray(DRIVER_UNITS[1:4])) @ legacy_factors
    all_factors_full = pure[:, 1:] @ (-exposures[1:, 0] / np.asarray(DRIVER_UNITS[1:]))
    policies = np.vstack((
        np.zeros(7),
        np.pad(legacy_full, (0, 3)),
        raw_hedges,
        pure_hedges,
        raw_hedges.sum(axis=0),
        pure_hedges.sum(axis=0),
        all_factors_full,
    ))
    return policies, np.vstack((raw_knobs, pure_knobs))


def capped_weights(weights: FloatArray, gross_caps: Sequence[float]) -> FloatArray:
    """Scale all net fund legs together to meet each gross notional cap."""
    gross = np.abs(weights).sum()
    scales = np.ones(len(gross_caps))
    if gross > 0:
        scales = np.minimum(scales, np.asarray(gross_caps) / gross)
    return scales[:, None] * weights


def evaluate_macro(
    inputs: MacroInputs,
    config: ComparisonConfig,
    condition_limit: float,
    symbols: tuple[str, ...],
    *,
    gross_caps: Sequence[float] = (),
) -> MacroResult:
    """Evaluate normalized knobs and COP hedges on one walk-forward sample."""
    rows = inputs.rows
    if not rows:
        raise ValueError("no weekly returns for macro factor calibration")
    nominal_moves = reference_moves(rows)
    features = np.column_stack((nominal_moves, inputs.macro_moves))
    features[:, Factor.YIELD] -= inputs.macro_moves[:, 1]
    cop_returns = np.fromiter((row.cop_excess for row in rows), dtype=np.float64)
    targets = np.column_stack((cop_returns, inputs.fund_returns))
    names = ["Unhedged", "Iteration 5 pure combined"]
    knob_names: list[str] = []
    for style in ("Simple", "Pure"):
        for driver in MACRO_NAMES:
            name = f"{style} {driver.lower()}"
            names.append(name)
            knob_names.append(name)
    names.extend(("Simple macro combined", "Pure macro combined", ALL_SIX_POLICY))
    policy_caps: list[float | None] = [None] * len(names)
    for cap in gross_caps:
        names.append(f"{ALL_SIX_POLICY}, {cap * 100:g}% cap")
        policy_caps.append(cap)
    includes_cop = np.r_[np.ones(len(names)), np.zeros(len(knob_names))]
    previous_weights = np.zeros((len(includes_cop), len(symbols)))
    gross = np.zeros(len(includes_cop))
    costs = np.zeros(len(includes_cop))
    held_out_features: list[FloatArray] = []
    quarterly_pnl: list[FloatArray] = []
    held_out: list[date] = []
    skipped: list[date] = []
    last_quarter_friday = rows[0].friday
    for training, test in quarter_windows(rows, config.lookback_years):
        exposures, full_rank = fit_exposures(features[training], targets[training])
        legacy, legacy_rank = fit_exposures(nominal_moves[training], targets[training, :5])
        if not full_rank or not legacy_rank:
            skipped.append(rows[test.start].friday)
            continue
        fitted = macro_weights(exposures, legacy, config.coefficient_floor, condition_limit)
        if fitted is None:
            skipped.append(rows[test.start].friday)
            continue
        policies, knobs = fitted
        weights = np.vstack((policies, capped_weights(policies[-1], gross_caps), knobs))
        net, cost = quarter_pnl(targets[test], includes_cop, weights, previous_weights, config)
        previous_weights = weights
        costs += cost
        gross = np.maximum(gross, np.abs(weights).sum(axis=1))
        quarterly_pnl.append(net)
        held_out_features.append(features[test])
        held_out.extend(row.friday for row in rows[test])
        last_quarter_friday = rows[test.start].friday
    if not held_out:
        raise ValueError("no eligible held-out weeks after macro factor calibration")
    pnl = np.concatenate(quarterly_pnl, axis=0)
    evaluation = np.concatenate(held_out_features, axis=0)
    realized, full_rank = fit_exposures(evaluation, pnl)
    if not full_rank:
        raise ValueError("held-out macro exposure regression lacks full rank")
    risks = annualized_unwanted_risk(evaluation, realized)
    residual_volatility = (pnl - evaluation @ realized).std(axis=0, ddof=1) * np.sqrt(52)
    policies: list[MacroPolicyResult] = []
    for index, name in enumerate(names):
        risk = float(risks[index])
        policies.append(MacroPolicyResult(
            name,
            tuple(map(float, realized[:, index])),
            signed_ratio(float(realized[Factor.OIL, index]), float(realized[Factor.OIL, 0]),
                         config.coefficient_floor),
            risk,
            exposure_suppression(risk, float(risks[0]), config.coefficient_floor),
            float(residual_volatility[index]),
            float(pnl[:, index].min()),
            float(gross[index]),
            float(costs[index]),
            policy_caps[index],
        ))
    knobs: list[MacroKnobResult] = []
    for index, name in enumerate(knob_names):
        column = len(names) + index
        off_target = realized[:, column].copy()
        off_target[4 + index % len(MACRO_NAMES)] = 0
        off_target_risk = (evaluation @ off_target).std(ddof=1) * np.sqrt(52)
        knobs.append(MacroKnobResult(
            name, tuple(map(float, realized[:, column])), float(off_target_risk),
            float(gross[column]), float(costs[column]), tuple(map(float, previous_weights[column])),
        ))
    return MacroResult(
        tuple(held_out), tuple(skipped), last_quarter_friday, symbols, tuple(policies), tuple(knobs),
        tuple(map(float, evaluation.std(axis=0, ddof=1))),
    )


def run_macro_comparison(input_dir: Path, config: ComparisonConfig) -> MacroResult:
    """Run the macro comparison using the three new funds and four pilot funds."""
    if (config.macro_factors is None or config.combined is None
            or config.pure_factor is None or config.rate_dollar is None):
        raise ValueError("macro comparison requires macro_factors, combined, pure_factor and rate_dollar settings")
    symbols = (
        config.spy_symbol, config.rate_dollar.ief_symbol, config.rate_dollar.uup_symbol,
        config.pure_factor.oil_symbol, *config.macro_factors.symbols,
    )
    inputs = load_macro_inputs(input_dir, config, config.macro_factors, symbols)
    return evaluate_macro(
        inputs, config, config.combined.max_condition_number, symbols,
        gross_caps=config.macro_factors.gross_caps or (),
    )
