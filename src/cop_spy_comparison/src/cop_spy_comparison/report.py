"""Render hedge comparisons as compact Markdown reports."""

from cop_spy_comparison.comparison import ComparisonResult
from cop_spy_comparison.config import ComparisonConfig, RateDollarConfig


def _ratio(value: float | None) -> str:
    """Format a signed ratio as a percentage or mark it unavailable."""
    if value is None:
        return "N/A"
    return f"{value * 100:.2f}%"


def _policy_lines(
    result: ComparisonResult, symbol: str, target_label: str, heading: str
) -> list[str]:
    """Format a candidate's evaluation period, exposures and performance."""
    lines = [
        f"The held-out period runs from {result.first_friday} to {result.last_friday} "
        f"and covers {result.weeks} common weeks. "
        f"The fit skipped {result.skipped_quarters} eligible quarters.",
        "",
        f"{heading} Realized conditional exposures",
        "",
        f"| Requested {symbol} hedge | Oil (% / $1 per barrel) | Equity (% / 1%) | "
        f"Yield (bp / 1 bp) | Dollar (% / 1%) | Oil retention | {target_label} suppression |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for policy in result.policies:
        oil, market, yield_beta, dollar = policy.coefficients
        lines.append(
            f"| {policy.fraction:.0%} | {oil * 100:.4f} | {market:.4f} | "
            f"{yield_beta * 10000:.4f} | {dollar:.4f} | "
            f"{_ratio(policy.oil_retention)} | {_ratio(policy.target_suppression)} |"
        )
    lines.extend(
        [
            "",
            f"{heading} Held-out performance",
            "",
            f"| Requested {symbol} hedge | Average signed hedge weight | "
            "Worst net weekly excess return |",
            "|---|---:|---:|",
        ]
    )
    for policy in result.policies:
        lines.append(
            f"| {policy.fraction:.0%} | {policy.average_weight:.2%} | "
            f"{policy.worst_week:.2%} |"
        )
    return lines


def _peer_lines(
    result: ComparisonResult, config: ComparisonConfig, heading: str
) -> list[str]:
    """Report the peer spread on this candidate's held-out weeks."""
    return [
        "",
        f"{heading} Peer spread",
        "",
        f"{config.cop_symbol} minus the equal-weight mean of "
        f"{' and '.join(config.peer_symbols)}. "
        f"The mean weekly spread was {result.peer_mean:.4%}. "
        f"Its conditional oil exposure was {result.peer_oil * 100:.4f}% per $1 per barrel.",
    ]


def _method_lines(config: ComparisonConfig, symbol: str, target_label: str) -> list[str]:
    """Explain the shared sizing, cost and evaluation assumptions."""
    return [
        "",
        "## Method",
        "",
        f"Quarterly sizing uses the preceding {config.lookback_years} calendar years "
        "of weekly returns, with an intercept and all four reference factors. "
        "Weights remain fixed within each quarter. Net excess P&L is measured "
        f"per dollar of original {config.cop_symbol} capital.",
        "",
        f"Trading costs are {config.trading_cost_bps:g} bp per unit of absolute "
        f"{symbol} weight change. Annual borrow costs are "
        f"{config.annual_borrow_cost_bps:g} bp on short {symbol} notional. "
        "Costs are illustrative. Intra-quarter rebalancing, "
        "final liquidation and margin are excluded. Weekly cash uses the prior "
        "three-month bill discount-rate quote divided by 100 and 52.",
        "",
        "Oil retention is the signed ratio to unhedged oil exposure. "
        f"{target_label} suppression is one minus the ratio of absolute "
        f"{target_label.lower()} exposures. "
        "Ratios are unavailable when the baseline is near zero. "
        "Peer returns are excluded from hedge sizing and oil retention.",
    ]


def render_report(result: ComparisonResult, config: ComparisonConfig) -> str:
    """Format the original SPY comparison."""
    lines = [f"# {config.cop_symbol} and {config.spy_symbol} hedge comparison", ""]
    lines.extend(_policy_lines(result, config.spy_symbol, "Market", "##"))
    lines.extend(_peer_lines(result, config, "##"))
    lines.extend(_method_lines(config, config.spy_symbol, "Market"))
    return "\n".join(lines) + "\n"


def render_rate_dollar_report(
    yield_result: ComparisonResult,
    dollar_result: ComparisonResult,
    config: ComparisonConfig,
    settings: RateDollarConfig,
) -> str:
    """Format separate yield and dollar hedge comparisons on the shared calendar."""
    lines = [f"# {config.cop_symbol} rate and dollar hedge comparisons"]
    candidates = (
        (settings.ief_symbol, yield_result, "10-year yield", "Yield"),
        (settings.uup_symbol, dollar_result, "broad dollar", "Dollar"),
    )
    for symbol, result, label, target_label in candidates:
        lines.extend(["", f"## {symbol} hedge for the {label}", ""])
        lines.extend(_policy_lines(result, symbol, target_label, "###"))
        lines.extend(_peer_lines(result, config, "###"))
    lines.extend(_method_lines(config, "fund", "Target"))
    return "\n".join(lines) + "\n"
