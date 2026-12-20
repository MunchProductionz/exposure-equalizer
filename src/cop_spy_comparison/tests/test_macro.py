"""Verify the seven-driver calibration and the raw inflation reference trade."""

import numpy as np

from cop_spy_comparison.macro import MACRO_UNITS, capped_weights, macro_weights


def test_macro_baskets_preserve_oil_and_neutralize_other_training_factors() -> None:
    """Check unit standalone bets and the six-target COP hedge with cross-loadings."""
    funds = np.diag([1.2, -0.001, 0.8, 0.02, -0.0004, 0.001, 0.015])
    funds = funds[[3, 0, 1, 2, 4, 5, 6]]
    funds[0, 4:] = (0.001, 0.002, -0.004)
    funds[1, 6] = -0.3
    funds[2, 5] = -0.0008
    funds[5, 0] = 0.0002
    cop = np.array([0.008, 0.6, 0.0005, -0.3, -0.0001, 0.0003, -0.002])
    exposures = np.column_stack((cop, funds))

    fitted = macro_weights(exposures, exposures[:4, :5], 1e-6, 100)

    assert fitted is not None
    policies, knobs = fitted
    target = np.vstack((np.zeros((4, 3)), np.diag(MACRO_UNITS)))
    np.testing.assert_allclose(funds @ knobs[3:].T, target, atol=1e-12)
    np.testing.assert_allclose(np.diag((funds @ knobs[:3].T)[4:]), MACRO_UNITS)
    np.testing.assert_allclose((funds @ knobs[1])[2], 0, atol=1e-12)
    np.testing.assert_allclose(funds @ policies[-2], np.r_[np.zeros(4), -cop[4:]], atol=1e-12)
    np.testing.assert_allclose(cop + funds @ policies[-1], np.r_[cop[0], np.zeros(6)], atol=1e-12)


def test_gross_cap_preserves_oil_neutrality_and_leg_proportions() -> None:
    """Scale a net hedge at active caps and preserve it at inactive caps."""
    weights = np.array([-2.0, 1.0, 1.0])
    oil_betas = np.array([1.0, 1.0, 1.0])
    caps = (0.0, 2.0, 4.0, 5.0)

    capped = capped_weights(weights, caps)

    np.testing.assert_allclose(capped, np.array([0.0, 0.5, 1.0, 1.0])[:, None] * weights)
    np.testing.assert_allclose(capped @ oil_betas, 0)
    assert np.all(np.abs(capped).sum(axis=1) <= caps)
    np.testing.assert_allclose(capped_weights(np.zeros(3), caps), np.zeros((4, 3)))
