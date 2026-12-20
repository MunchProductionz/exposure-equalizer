"""Verify pure-factor calibration and common-calendar evaluation."""

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

from cop_spy_comparison.combined import evaluate_combined
from cop_spy_comparison.config import ComparisonConfig
from cop_spy_comparison.data import WeeklyReturn
from cop_spy_comparison.sizing import KNOB_TARGETS, pure_factor_weights
from exposure_equalizer.config import load_config

FUND_EXPOSURES = np.array([
    [0.001, 0.002, 0.003, 0.015],
    [1.2, 0.05, -0.1, 0.2],
    [0.0001, -0.0007, 0.00015, -0.0002],
    [0.1, 0.2, 0.7, -0.15],
])


def test_pure_baskets_target_one_driver_and_leave_oil_flat() -> None:
    """Use all four tradables to reach signed unit targets and zero off-target betas."""
    weights = pure_factor_weights(FUND_EXPOSURES, 100)

    assert weights is not None
    target = np.vstack((np.zeros((1, 3)), np.diag(KNOB_TARGETS)))
    np.testing.assert_allclose(FUND_EXPOSURES @ weights.T, target, atol=1e-12)
    singular = FUND_EXPOSURES.copy()
    singular[:, 3] = singular[:, 0]
    assert pure_factor_weights(singular, 100) is None


def test_pure_calibration_uses_prior_data_and_shares_baseline_weeks() -> None:
    """Keep the existing policies and dates while fitting the new weights from prior data."""
    root = Path(__file__).resolve().parents[3]
    config = load_config(root / "configs" / "base.yaml")
    settings = ComparisonConfig.model_validate(config.projects["cop_spy_comparison"])
    assert settings.combined is not None
    random = np.random.default_rng(42)
    rows: list[WeeklyReturn] = []
    features = random.normal(size=(170, 4)) * np.array([3.0, 0.02, 5.0, 0.01])
    fund_returns = features @ FUND_EXPOSURES
    cop_returns = features @ np.array([0.008, 0.9, 0.0005, -0.3])
    for index, movements in enumerate(features):
        friday = date(2016, 1, 1) + timedelta(weeks=index)
        oil, market, rate, dollar = map(float, movements)
        rows.append(WeeklyReturn(
            friday, (oil, market, rate, dollar), float(cop_returns[index]), 0.0, 0.0
        ))
    symbols = ("SPY", "IEF", "UUP", "USO")
    baseline = evaluate_combined(rows, fund_returns[:, :3], settings, settings.combined, symbols[:3])
    result = evaluate_combined(rows, fund_returns, settings, settings.combined, symbols)
    changed_returns = fund_returns.copy()
    changed_returns[-len(result.held_out_fridays):] *= 2
    perturbed = evaluate_combined(rows, changed_returns, settings, settings.combined, symbols)

    assert result.held_out_fridays == baseline.held_out_fridays
    assert result.first_friday == date(2019, 1, 4)
    assert len(result.policies) == 17 and len(result.knobs) == 6
    for original, candidate in zip(baseline.policies, result.policies[:9], strict=True):
        assert original.name == candidate.name
        assert original.coefficients == pytest.approx(candidate.coefficients)
        assert original.average_weights == pytest.approx(candidate.average_weights[:3])
        assert candidate.average_weights[3] == 0
    for candidate, changed in zip(result.policies, perturbed.policies, strict=True):
        assert candidate.average_weights == pytest.approx(changed.average_weights)
