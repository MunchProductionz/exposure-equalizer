"""Embed held-out COP exposures and gross-cap policies in a standalone page."""

import json
from importlib.resources import files

from cop_spy_comparison.macro import ALL_SIX_POLICY, MacroResult


def render_macro_html(result: MacroResult, symbol: str) -> str:
    """Render the same policies and dates as the Markdown backtest report."""
    policies: list[dict[str, object]] = []
    for policy in result.policies:
        if policy.name == ALL_SIX_POLICY or policy.gross_cap is not None:
            policies.append({
                "cap": policy.gross_cap,
                "betas": policy.coefficients,
                "riskReduction": policy.risk_reduction,
                "oilRetention": policy.oil_retention,
                "gross": policy.max_gross,
            })
    data = {
        "symbol": symbol,
        "firstFriday": result.fridays[0].isoformat(),
        "lastFriday": result.fridays[-1].isoformat(),
        "weeks": len(result.fridays),
        "typicalMoves": result.typical_moves,
        "unhedgedBetas": result.policies[0].coefficients,
        "policies": policies,
    }
    serialized = json.dumps(data, allow_nan=False).replace("<", r"\u003c")
    template = files("cop_spy_comparison").joinpath("cop_exposures.html").read_text(encoding="utf-8")
    return template.replace("__COP_EXPOSURE_DATA__", serialized)
