"""Render hedge comparisons as compact Markdown reports."""

from cop_spy_comparison.combined import CombinedResult
from cop_spy_comparison.comparison import ComparisonResult
from cop_spy_comparison.config import CombinedConfig, ComparisonConfig, RateDollarConfig
from cop_spy_comparison.data import Features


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


def render_combined_report(
    result: CombinedResult, config: ComparisonConfig, settings: CombinedConfig
) -> str:
    """Format the common-calendar comparison of individual and combined hedges."""
    spy_symbol, ief_symbol, uup_symbol = result.symbols
    lines = [
        f"# {config.cop_symbol} combined hedge comparison",
        "",
        f"The held-out period runs from {result.first_friday} to {result.last_friday} "
        f"and covers {result.weeks} common weeks. The fit skipped {result.skipped_quarters} eligible quarters.",
        "",
        "## Held-out attribution and performance",
        "",
        "| Policy | Oil retention | Unwanted risk, annualized | Risk reduction | "
        "Unexplained volatility, annualized | Worst net weekly excess return |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for policy in result.policies:
        lines.append(
            f"| {policy.name} | {_ratio(policy.oil_retention)} | {policy.unwanted_risk:.2%} | "
            f"{_ratio(policy.risk_reduction)} | {policy.residual_volatility:.2%} | {policy.worst_week:.2%} |"
        )
    lines.extend([
        "",
        "## Hedge holdings",
        "",
        f"| Policy | Average {spy_symbol} | Average {ief_symbol} | Average {uup_symbol} "
        "| Max gross hedge |",
        "|---|---:|---:|---:|---:|",
    ])
    for policy in result.policies:
        spy, ief, uup = policy.average_weights
        lines.append(
            f"| {policy.name} | {spy:.2%} | {ief:.2%} | {uup:.2%} | {policy.max_gross:.2%} |"
        )
    lines.extend([
        "",
        "## Method",
        "",
        f"Quarterly sizing uses the preceding {config.lookback_years} calendar years of weekly "
        "returns with an intercept and all four reference factors. Individual hedges target their "
        "respective exposures. The combined hedge solves for zero market, yield and dollar "
        "exposure using all fund cross-loadings. Weights remain fixed within each quarter. "
        f"The maximum permitted row-normalized condition number is {settings.max_condition_number:g}.",
        "",
        f"Weights are signed notionals per dollar of original {config.cop_symbol} capital. "
        "Average weights are weighted by weeks. Maximum gross hedge is the largest sum of "
        "absolute fund notionals across quarters, excluding the original COP position.",
        "",
        f"Trading costs are {config.trading_cost_bps:g} bp per unit of absolute weight change "
        f"per leg. Annual borrow costs are {config.annual_borrow_cost_bps:g} bp on short fund "
        "notional. Costs start from zero holdings and use the prior evaluated weights thereafter. "
        "Intra-quarter rebalancing and final liquidation are excluded. Weekly cash uses the prior "
        "three-month bill discount-rate quote divided by 100 and 52.",
        "",
        "Each policy's net excess P&L is regressed on the four drivers over pooled held-out weeks "
        "for retrospective attribution. Unwanted risk is the sample standard deviation of the "
        "summed market, yield and dollar contributions, multiplied by the square root of 52. "
        "Unexplained volatility uses the regression residuals with the same annualization. "
        "Oil retention is the signed ratio to unhedged oil exposure. Risk reduction is one minus "
        "the ratio to unhedged unwanted risk. Ratios are unavailable when the baseline is near zero.",
    ])
    return "\n".join(lines) + "\n"


def _exposure_cells(coefficients: Features) -> str:
    """Format oil, market, yield, and dollar sensitivities in report units."""
    oil, market, yield_beta, dollar = coefficients
    return f"{oil * 100:.4f} | {market:.4f} | {yield_beta * 10_000:.4f} | {dollar:.4f}"


def render_pure_factor_report(
    result: CombinedResult, config: ComparisonConfig, settings: CombinedConfig
) -> str:
    """Compare calibrated standalone knobs and their effects on COP policies."""
    factor_columns = "Oil (% / $1 per barrel) | Market (% / 1%) | Yield (bp / bp) | Dollar (% / 1%)"
    lines = [
        f"# {config.cop_symbol} pure-factor hedge comparison",
        "",
        f"Held out {result.weeks} common weeks from {result.first_friday} to {result.last_friday}. "
        f"The existing comparison skipped {result.skipped_quarters} eligible quarters.",
        "",
        "## COP hedge comparison",
        "",
        f"| Policy | Oil retention | {factor_columns} | Unwanted risk, annualized | "
        "Risk reduction | Unexplained volatility, annualized | Worst week |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for policy in result.policies:
        lines.append(
            f"| {policy.name} | {_ratio(policy.oil_retention)} | "
            f"{_exposure_cells(policy.coefficients)} | {policy.unwanted_risk:.2%} | "
            f"{_ratio(policy.risk_reduction)} | {policy.residual_volatility:.2%} | "
            f"{policy.worst_week:.2%} |"
        )
    holdings_columns = " | ".join(result.symbols)
    lines.extend([
        "",
        "## COP hedge holdings and costs",
        "",
        f"| Policy | {holdings_columns} | Maximum gross hedge | Trading and borrow cost |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for policy in result.policies:
        holdings = " | ".join(f"{weight:.2%}" for weight in policy.average_weights)
        lines.append(
            f"| {policy.name} | {holdings} | {policy.max_gross:.2%} | {policy.cumulative_cost:.2%} |"
        )
    lines.extend([
        "",
        "## Standalone knobs on the same weeks",
        "",
        f"| Knob | {factor_columns} | Trading and borrow cost |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for knob in result.knobs:
        lines.append(
            f"| {knob.name} | {_exposure_cells(knob.coefficients)} | {knob.cumulative_cost:.2%} |"
        )
    lines.extend([
        "",
        "## Method",
        "",
        f"Each quarterly fit uses the preceding {config.lookback_years} calendar years of weekly "
        f"returns. Each pure basket uses {' / '.join(result.symbols)} and is fitted independently "
        "of COP. The calibration target is +1 in the displayed units for its named driver "
        "and zero for the other three, including WTI spot. The standalone raw ETFs are scaled "
        "to the same calibration targets for their respective drivers.",
        "",
        "Each pure COP hedge scales its basket by the requested fraction of COP's estimated "
        "target sensitivity with the opposite sign. The pure combined policies sum the basket "
        "positions before charging costs. The three-fund combined policies use the original "
        "market, yield, and dollar targets. "
        f"The row-normalized condition limit is {settings.max_condition_number:g}.",
        "",
        f"Costs are {config.trading_cost_bps:g} bp per unit traded and "
        f"{config.annual_borrow_cost_bps:g} bp annualized on short notional. COP weights and "
        "cumulative costs are reported per dollar of original COP capital. Standalone costs are "
        "per unit of the normalized basket. Held-out sensitivities are pooled estimates on net excess P&L. "
        "Oil retention is the signed oil beta relative to unhedged COP. Unwanted risk is the "
        "annualized volatility of the summed market, yield, and dollar contributions.",
        "",
        f"{result.symbols[-1]} provides traded oil exposure while spot WTI remains the reference. "
        "Tracking differences and changes in ETF sensitivities can leave residual oil exposure "
        "out of sample.",
    ])
    return "\n".join(lines) + "\n"
