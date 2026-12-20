"""Check combined sizing and covariance-aware attribution."""

import numpy as np
import pytest

from cop_spy_comparison.combined import annualized_unwanted_risk, hedge_weights


def test_combined_solve_uses_cross_loadings() -> None:
    """Cancel all three unwanted exposures using the full fund matrix."""
    exposures = np.array([
        [1.0, 0.1, 0.2, 0.3],
        [0.8, 1.2, 0.2, -0.1],
        [0.02, -0.03, -0.04, 0.01],
        [0.4, 0.1, 0.3, 0.7],
    ])
    weights = hedge_weights(exposures, 0.000001, 100)
    assert weights is not None
    np.testing.assert_allclose(exposures[1:, 1:] @ weights[8], -exposures[1:, 0])
    np.testing.assert_allclose(weights[7], weights[8] / 2)
    assert weights[2, 0] == pytest.approx(-0.8 / 1.2)
    assert weights[4, 1] == pytest.approx(0.5)
    assert weights[6, 2] == pytest.approx(-0.4 / 0.7)


def test_unwanted_risk_includes_covariance() -> None:
    """Opposing contributions cancel before the risk is measured."""
    features = np.array([
        [0.0, 1.0, 1.0, 0.0],
        [0.0, -1.0, -1.0, 0.0],
        [0.0, 2.0, 2.0, 0.0],
    ])
    coefficients = np.array([[0.0], [1.0], [-1.0], [0.0]])
    assert annualized_unwanted_risk(features, coefficients)[0] == pytest.approx(0)


def test_condition_check_is_independent_of_reference_units() -> None:
    """Reject singular matrices and preserve conditioning under row rescaling."""
    exposures = np.array([
        [0.0, 0.0, 0.0, 0.0],
        [0.8, 1.0, 0.2, 0.1],
        [0.2, 0.1, 1.0, 0.2],
        [0.4, 0.2, 0.1, 1.0],
    ])
    original = hedge_weights(exposures, 0.000001, 100)
    exposures[2] *= 100
    scaled = hedge_weights(exposures, 0.000001, 100)
    assert original is not None and scaled is not None
    np.testing.assert_allclose(original, scaled)
    exposures[3] = exposures[1]
    assert hedge_weights(exposures, 0.000001, 100) is None
