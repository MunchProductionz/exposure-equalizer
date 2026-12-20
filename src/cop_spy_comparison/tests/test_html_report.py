"""Verify that the standalone report embeds the all-six backtest data."""

import json
from dataclasses import replace
from datetime import date

from cop_spy_comparison.html_report import render_macro_html
from cop_spy_comparison.macro import ALL_SIX_POLICY, MacroPolicyResult, MacroResult


def test_html_uses_common_weekly_moves_and_only_all_six_policies() -> None:
    """Share the baseline and risk results while excluding other comparisons."""
    baseline = MacroPolicyResult(
        name="Unhedged",
        coefficients=(0.01, 0.5, 0.0001, -0.3, 0.0002, 0.0001, -0.002),
        oil_retention=1.0,
        unwanted_risk=0.1,
        risk_reduction=0.0,
        residual_volatility=0.2,
        worst_week=-0.1,
        max_gross=0.0,
        costs=0.0,
        gross_cap=None,
    )
    capped = replace(
        baseline, name="Capped test", gross_cap=0.0, risk_reduction=0.35, oil_retention=0.99
    )
    result = MacroResult(
        fridays=(date(2024, 1, 5), date(2024, 1, 12)),
        skipped_fridays=(),
        last_quarter_friday=date(2024, 1, 5),
        symbols=("SPY", "IEF", "UUP", "USO", "IGHG", "TIP", "VIXY"),
        policies=(baseline, replace(baseline, name="Other hedge"),
                  replace(baseline, name=ALL_SIX_POLICY), capped),
        knobs=(),
        typical_moves=(5.0, 0.02, 8.0, 0.007, 5.0, 4.0, 3.0),
    )

    html = render_macro_html(result, "COP")
    embedded = html.split('id="backtest-data">', 1)[1].split("</script>", 1)[0]
    data = json.loads(embedded)

    assert data["weeks"] == 2 and data["firstFriday"] == "2024-01-05"
    assert data["typicalMoves"] == list(result.typical_moves)
    assert data["unhedgedBetas"] == list(baseline.coefficients)
    assert [policy["cap"] for policy in data["policies"]] == [None, 0.0]
    assert data["policies"][1]["riskReduction"] == 0.35
    assert data["policies"][1]["oilRetention"] == 0.99
