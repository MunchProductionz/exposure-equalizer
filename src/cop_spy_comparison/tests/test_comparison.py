"""Check temporal separation and signed comparison arithmetic."""

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

from cop_spy_comparison.comparison import (
    Factor,
    evaluate_policies,
    market_suppression,
    signed_ratio,
)
from cop_spy_comparison.config import ComparisonConfig
from cop_spy_comparison.data import WeeklyMark, WeeklyReturn, weekly_returns
from exposure_equalizer.config import load_config


@pytest.fixture
def comparison_config() -> ComparisonConfig:
    """Load the comparison defaults through the shared configuration loader."""
    root = Path(__file__).resolve().parents[3]
    config = load_config(root / "configs" / "base.yaml")
    return ComparisonConfig.model_validate(config.projects["cop_spy_comparison"])


def test_sizing_uses_only_prior_quarters(comparison_config: ComparisonConfig) -> None:
    """Changing held-out returns leaves that quarter's hedge weights unchanged."""
    random = np.random.default_rng(42)
    rows: list[WeeklyReturn] = []
    changed: list[WeeklyReturn] = []
    friday = date(2016, 1, 1)
    while friday <= date(2019, 3, 29):
        values = random.normal(size=4)
        features = (float(values[0]), float(values[1]), float(values[2]), float(values[3]))
        cop = 0.01 * features[0] + 0.8 * features[1]
        spy = 1.2 * features[1]
        rows.append(WeeklyReturn(friday, features, cop, spy, 0.0))
        if friday >= date(2019, 1, 1):
            cop += 10 * features[1]
            spy -= 20 * features[1]
        changed.append(WeeklyReturn(friday, features, cop, spy, 0.0))
        friday += timedelta(days=7)

    original = evaluate_policies(rows, comparison_config)
    perturbed = evaluate_policies(changed, comparison_config)

    assert original.first_friday == date(2019, 1, 4)
    assert original.policies[1].average_weight == pytest.approx(-0.5 * 0.8 / 1.2)
    assert original.policies[2].average_weight == pytest.approx(-0.8 / 1.2)
    for original_policy, changed_policy in zip(original.policies, perturbed.policies):
        assert original_policy.average_weight == pytest.approx(changed_policy.average_weight)


def test_signed_ratios_and_suppression() -> None:
    """Preserve negative retention and suppression and handle zero baselines."""
    assert signed_ratio(-2, 1, 0.000001) == -2
    assert market_suppression(-2, 1, 0.000001) == -1
    assert signed_ratio(1, 0, 0.000001) is None
    assert market_suppression(1, 0, 0.000001) is None


def test_target_selection_preserves_trade_sign(comparison_config: ComparisonConfig) -> None:
    """Size each hedge from its target and retain the negative yield beta."""
    random = np.random.default_rng(12)
    rows: list[WeeklyReturn] = []
    friday = date(2016, 1, 1)
    while friday <= date(2019, 3, 29):
        values = random.normal(size=4)
        features = (float(values[0]), float(values[1]), float(values[2]), float(values[3]))
        cop = 0.8 * features[1] + 0.02 * features[2] + 0.4 * features[3]
        fund = 1.2 * features[1] - 0.04 * features[2] + 0.7 * features[3]
        rows.append(WeeklyReturn(friday, features, cop, fund, 0.0))
        friday += timedelta(days=7)

    yield_result = evaluate_policies(rows, comparison_config, target=Factor.YIELD)
    dollar_result = evaluate_policies(rows, comparison_config, target=Factor.DOLLAR)

    assert yield_result.policies[2].average_weight == pytest.approx(0.5)
    assert dollar_result.policies[2].average_weight == pytest.approx(-0.4 / 0.7)


def test_weekly_cash_peer_and_gap_arithmetic(comparison_config: ComparisonConfig) -> None:
    """Use prior cash, equal peer weights and consecutive weekly marks only."""
    before = {
        "COP": 100.0,
        "SPY": 100.0,
        "EOG": 100.0,
        "FANG": 100.0,
        "DCOILWTICO": 50.0,
        "SP500": 100.0,
        "DGS10": 2.0,
        "DTWEXBGS": 100.0,
        "DTB3": 5.2,
    }
    after = {
        "COP": 104.0,
        "SPY": 102.0,
        "EOG": 101.0,
        "FANG": 103.0,
        "DCOILWTICO": 48.0,
        "SP500": 101.0,
        "DGS10": 2.1,
        "DTWEXBGS": 99.0,
        "DTB3": 10.4,
    }
    marks = [
        WeeklyMark(date(2020, 1, 3), before),
        WeeklyMark(date(2020, 1, 10), after),
        WeeklyMark(date(2020, 1, 24), before),
    ]

    rows = weekly_returns(marks, comparison_config)

    assert len(rows) == 1
    assert rows[0].features == pytest.approx((-2, 0.01, 10, -0.01))
    assert rows[0].cop_excess == pytest.approx(0.039)
    assert rows[0].hedge_excess == pytest.approx(0.019)
    assert rows[0].peer_spread == pytest.approx(0.02)
