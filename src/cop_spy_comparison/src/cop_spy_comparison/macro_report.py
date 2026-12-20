"""Render the expanded factor comparison as a Markdown report."""

from cop_spy_comparison.config import ComparisonConfig, MacroFactorConfig
from cop_spy_comparison.macro import DRIVER_UNITS, MacroResult

EXPOSURE_HEADER = (
    "Oil (% / $1 per barrel) | Market (% / 1%) | Real yield (bp / bp) | Dollar (% / 1%) | "
    "Credit (bp / bp) | Inflation (bp / bp) | Volatility (% / VIX point)"
)
EXPOSURE_SEPARATOR = "|---|" + "---:|" * 10


def _exposure_cells(coefficients: tuple[float, ...]) -> str:
    """Display all seven realized betas in the calibration units."""
    return " | ".join(
        f"{value / unit:.4f}" for value, unit in zip(coefficients, DRIVER_UNITS, strict=True)
    )


def _ratio(value: float | None) -> str:
    """Display a signed ratio or mark it unavailable."""
    return "N/A" if value is None else f"{value:.2%}"


def render_macro_report(
    result: MacroResult, config: ComparisonConfig, settings: MacroFactorConfig
) -> str:
    """Write both the standalone and holding-level comparisons."""
    skipped = ", ".join(map(str, result.skipped_fridays)) or "none"
    lines = [
        f"# {config.cop_symbol} credit, inflation and volatility hedge comparison",
        "",
        f"All policies share {len(result.fridays)} held-out weeks, from "
        f"{result.fridays[0]} to {result.fridays[-1]}. Skipped quarters by first Friday are {skipped}.",
        "",
        "## Standalone knobs",
        "",
        f"| Knob | {EXPOSURE_HEADER} | Off-target risk, annualized | Max gross | Costs |",
        EXPOSURE_SEPARATOR,
    ]
    for knob in result.knobs:
        lines.append(
            f"| {knob.name} | {_exposure_cells(knob.coefficients)} | "
            f"{knob.off_target_risk:.2%} | {knob.max_gross:.2%} | {knob.costs:.2%} |"
        )
    holdings_header = " | ".join(result.symbols)
    lines.extend([
        "",
        f"## Standalone weights for the test quarter beginning near {result.last_quarter_friday}",
        "",
        f"| Knob | {holdings_header} |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for knob in result.knobs:
        holdings = " | ".join(f"{weight:.2%}" for weight in knob.last_weights)
        lines.append(f"| {knob.name} | {holdings} |")
    lines.extend([
        "",
        "## COP hedge policies",
        "",
        f"| Policy | {EXPOSURE_HEADER} | Oil retention | Unwanted risk, annualized | Risk reduction |",
        EXPOSURE_SEPARATOR,
    ])
    for policy in result.policies:
        lines.append(
            f"| {policy.name} | {_exposure_cells(policy.coefficients)} | "
            f"{_ratio(policy.oil_retention)} | {policy.unwanted_risk:.2%} | "
            f"{_ratio(policy.risk_reduction)} |"
        )
    lines.extend([
        "",
        "## COP implementation and performance",
        "",
        "| Policy | Max gross hedge | Trading and borrow cost | Unexplained volatility, annualized | Worst week |",
        "|---|---:|---:|---:|---:|",
    ])
    for policy in result.policies:
        lines.append(
            f"| {policy.name} | {policy.max_gross:.2%} | {policy.costs:.2%} | "
            f"{policy.residual_volatility:.2%} | {policy.worst_week:.2%} |"
        )
    credit, inflation, volatility = settings.references
    lines.extend([
        "",
        "## Method",
        "",
        f"Credit uses changes in {credit}, inflation uses {inflation}, and volatility uses "
        f"{volatility}. Real-yield changes equal the change in the nominal yield minus the change "
        "in breakevens. The Iteration 5 comparator uses its original four drivers for sizing. "
        "All realized coefficients are measured against the seven-driver basis.",
        "",
        f"The four pilot funds and three new funds are {' / '.join(result.symbols)}. Calibrate on "
        f"the prior {config.lookback_years} calendar years, then freeze weights through each test "
        "quarter. The simple knobs are the credit and volatility funds and the inflation fund "
        "paired with a real-yield offset. Scale each to unit sensitivity to its named driver. "
        "The pure baskets target the same unit while setting the other six training betas to zero. "
        "The uncapped COP hedge policies target the full estimated exposure to their selected drivers. "
        "The combined policies net fund positions before charging costs.",
        "",
        "Standalone risk sums all attributed contributions other than the knob's target. COP "
        "unwanted risk sums the six non-oil contributions. Oil retention is signed relative to "
        "unhedged COP. Figures are based on pooled evaluation-period regressions and explicit "
        "trading and borrowing costs. Gross notional excludes the original COP holding. "
        "ETF futures roll effects enter through adjusted fund returns.",
    ])
    if settings.gross_caps:
        lines.extend([
            "",
            "The gross-cap policies start from the net all-six hedge and scale all seven ETF "
            "legs by the same fraction if their gross exceeds the cap. Gross is the sum of "
            "absolute hedge notionals per dollar of starting COP capital. Proportional scaling "
            "preserves the hedge's zero training-period oil beta and applies only a fraction "
            "of the intended non-oil offsets when the cap binds. The cap applies to the "
            "backtest's quarterly constant-dollar targets.",
        ])
    return "\n".join(lines) + "\n"
