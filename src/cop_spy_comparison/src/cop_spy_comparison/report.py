"""Render the comparison as a compact Markdown report."""

from cop_spy_comparison.comparison import ComparisonResult
from cop_spy_comparison.config import ComparisonConfig


def _ratio(value: float | None) -> str:
    """Format a signed ratio as a percentage or mark it unavailable."""
    if value is None:
        return "N/A"
    return f"{value * 100:.2f}%"


def render_report(result: ComparisonResult, config: ComparisonConfig) -> str:
    """Format policy exposures, performance, and separate peer statistics."""
    lines = [
        f"# {config.cop_symbol} and {config.spy_symbol} hedge comparison",
        "",
        f"The held-out period runs from {result.first_friday} to {result.last_friday} "
        f"and covers {result.weeks} common weeks. "
        f"The fit skipped {result.skipped_quarters} eligible quarters.",
        "",
        "## Realized conditional exposures",
        "",
        f"| Requested {config.spy_symbol} hedge | Oil (% / $1 per barrel) | Equity (% / 1%) | "
        "Yield (bp / 1 bp) | Dollar (% / 1%) | Oil retention | Market suppression |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for policy in result.policies:
        oil, market, yield_beta, dollar = policy.coefficients
        lines.append(
            f"| {policy.fraction:.0%} | {oil * 100:.4f} | {market:.4f} | "
            f"{yield_beta * 10000:.4f} | {dollar:.4f} | "
            f"{_ratio(policy.oil_retention)} | {_ratio(policy.market_suppression)} |"
        )
    lines.extend(
        [
            "",
            "## Held-out performance",
            "",
            f"| Requested {config.spy_symbol} hedge | Average signed hedge weight | "
            "Worst net weekly excess return |",
            "|---|---:|---:|",
        ]
    )
    for policy in result.policies:
        lines.append(
            f"| {policy.fraction:.0%} | {policy.average_weight:.2%} | "
            f"{policy.worst_week:.2%} |"
        )
    lines.extend(
        [
            "",
            "## Peer spread",
            "",
            f"{config.cop_symbol} minus the equal-weight mean of "
            f"{' and '.join(config.peer_symbols)}. "
            f"The mean weekly spread was {result.peer_mean:.4%}. "
            f"Its conditional oil exposure was {result.peer_oil * 100:.4f}% per $1 per barrel.",
            "",
            "## Method",
            "",
            f"Quarterly sizing uses the preceding {config.lookback_years} calendar years "
            "of weekly returns, with an intercept and all four reference factors. "
            "Weights remain fixed within each quarter. Net excess P&L is measured "
            f"per dollar of original {config.cop_symbol} capital.",
            "",
            f"Trading costs are {config.trading_cost_bps:g} bp per unit of absolute "
            f"{config.spy_symbol} weight change. Annual borrow costs are "
            f"{config.annual_borrow_cost_bps:g} bp on short {config.spy_symbol} notional. "
            "Costs are illustrative. Intra-quarter rebalancing, "
            "final liquidation and margin are excluded. Weekly cash uses the prior "
            "three-month bill discount-rate quote divided by 100 and 52.",
            "",
            "Oil retention is the signed ratio to unhedged oil exposure. Market "
            "suppression is one minus the ratio of absolute market exposures. "
            "Ratios are unavailable when the baseline is near zero. "
            "Peer returns are excluded from hedge sizing and oil retention.",
        ]
    )
    return "\n".join(lines) + "\n"
