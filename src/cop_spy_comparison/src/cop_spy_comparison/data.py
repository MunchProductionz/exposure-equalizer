"""Read daily CSV inputs and construct aligned weekly returns."""

import csv
from dataclasses import dataclass
from datetime import date, timedelta
from math import isfinite
from pathlib import Path
from typing import Sequence

from cop_spy_comparison.config import ComparisonConfig

Features = tuple[float, float, float, float]


@dataclass(frozen=True)
class WeeklyMark:
    """A common daily observation labeled by its week's Friday."""

    friday: date
    values: dict[str, float]


@dataclass(frozen=True)
class WeeklyReturn:
    """One consecutive weekly observation in regression units."""

    friday: date
    features: Features
    cop_excess: float
    hedge_excess: float
    peer_spread: float


def read_series(path: Path, column: str, *, positive: bool) -> dict[date, float]:
    """Read unique, finite dated observations from a source CSV."""
    observations: dict[date, float] = {}
    try:
        with path.open(encoding="utf-8", newline="") as source:
            reader = csv.DictReader(source)
            if reader.fieldnames != ["date", column]:
                raise ValueError(f"expected columns date,{column}")
            for row in reader:
                observation_date = date.fromisoformat(row["date"])
                value = float(row[column])
                if observation_date in observations:
                    raise ValueError(f"duplicate date {observation_date}")
                if not isfinite(value) or (positive and value <= 0):
                    raise ValueError(f"invalid value on {observation_date}")
                observations[observation_date] = value
        if not observations:
            raise ValueError("no observations")
    except (OSError, ValueError, TypeError, KeyError, csv.Error) as error:
        raise ValueError(f"{path}: {error}") from error
    return observations


def load_daily_series(
    input_dir: Path, config: ComparisonConfig, *, fund_symbols: Sequence[str] | None = None
) -> dict[str, dict[date, float]]:
    """Load the selected tradables and five reference series."""
    series: dict[str, dict[date, float]] = {}
    if fund_symbols is None:
        fund_symbols = (config.spy_symbol,)
    symbols = [config.cop_symbol, *fund_symbols, *config.peer_symbols]
    for symbol in symbols:
        series[symbol] = read_series(
            input_dir / "yahoo" / f"{symbol}.csv", "adjusted_close", positive=True
        )
    references = [
        config.oil_series,
        config.market_series,
        config.yield_series,
        config.dollar_series,
        config.cash_series,
    ]
    for identifier in references:
        if identifier in series:
            raise ValueError(f"series identifier occurs in both sources: {identifier}")
        series[identifier] = read_series(
            input_dir / "fred" / f"{identifier}.csv",
            "value",
            positive=identifier in {config.market_series, config.dollar_series},
        )
    return series


def weekly_marks(series: dict[str, dict[date, float]]) -> list[WeeklyMark]:
    """Select the latest common date in each completed Friday-ending week."""
    if not series:
        raise ValueError("no input series")
    common_dates: set[date] | None = None
    for observations in series.values():
        if common_dates is None:
            common_dates = set(observations)
        else:
            common_dates.intersection_update(observations)
    if not common_dates:
        raise ValueError("input series have no common observation dates")
    endpoint = max(common_dates)
    latest: dict[date, date] = {}
    for observation_date in sorted(common_dates):
        if observation_date.weekday() > 4:
            continue
        friday = observation_date + timedelta(days=4 - observation_date.weekday())
        if friday <= endpoint:
            latest[friday] = observation_date
    marks: list[WeeklyMark] = []
    for friday, observation_date in latest.items():
        values: dict[str, float] = {}
        for identifier, observations in series.items():
            values[identifier] = observations[observation_date]
        marks.append(WeeklyMark(friday, values))
    if len(marks) < 2:
        raise ValueError("fewer than two complete common weekly marks")
    return marks


def weekly_returns(
    marks: list[WeeklyMark], config: ComparisonConfig, *, hedge_symbol: str | None = None
) -> list[WeeklyReturn]:
    """Calculate returns only across consecutive Friday labels."""
    if hedge_symbol is None:
        hedge_symbol = config.spy_symbol
    returns: list[WeeklyReturn] = []
    for previous, current in zip(marks, marks[1:]):
        if current.friday - previous.friday != timedelta(days=7):
            continue
        before = previous.values
        after = current.values
        cash = before[config.cash_series] / 100 / 52
        cop = after[config.cop_symbol] / before[config.cop_symbol] - 1
        hedge = after[hedge_symbol] / before[hedge_symbol] - 1
        peer_mean = 0.0
        for symbol in config.peer_symbols:
            peer_mean += (after[symbol] / before[symbol] - 1) / 2
        features = (
            after[config.oil_series] - before[config.oil_series],
            after[config.market_series] / before[config.market_series] - 1,
            (after[config.yield_series] - before[config.yield_series]) * 100,
            after[config.dollar_series] / before[config.dollar_series] - 1,
        )
        returns.append(
            WeeklyReturn(current.friday, features, cop - cash, hedge - cash, cop - peer_mean)
        )
    if not returns:
        raise ValueError("no consecutive weekly observations")
    return returns
