# Iteration 6 — Credit, inflation compensation, and equity volatility

Fit three reusable baskets, compare them with simpler starting trades, and test how each changes COP's risk. Retain oil as the exposure to preserve.

## Drivers and trading instruments

| Driver | Weekly reference move | Starting trade |
| --- | --- | --- |
| U.S. investment-grade credit | Change in the Moody's Baa corporate yield spread over the 10-year Treasury, in basis points | IGHG, a Treasury-rate-hedged investment-grade corporate bond fund. [FRED BAA10Y](https://fred.stlouisfed.org/series/BAA10Y) · [IGHG](https://www.proshares.com/our-etfs/strategic/ighg) |
| Inflation compensation | Change in the 10-year breakeven rate, in basis points | TIP and an offsetting IEF leg sized to cancel the training-period real-yield beta. [FRED T10YIE](https://fred.stlouisfed.org/series/T10YIE) · [TIP](https://www.ishares.com/us/products/239467/ishares-tips-bond-etf) |
| U.S. equity volatility | Change in spot VIX, in index points | VIXY, which rolls short-term VIX futures. [FRED VIXCLS](https://fred.stlouisfed.org/series/VIXCLS) · [VIXY](https://www.proshares.com/our-etfs/strategic/vixy) |

The credit case uses the longer public Baa series so it can cover the original pilot period. BAA10Y is a yield spread proxy with maturity and composition differences from IGHG. The high-yield option-adjusted spread and HYHG/DHY remain separate candidates. FRED publishes only three years of the ICE high-yield series. [FRED ICE high-yield spread](https://fred.stlouisfed.org/series/BAMLH0A0HYM2)

## Construction and evaluation

- Use one common calendar and the original weekly cash adjustment. The extended reference basis is WTI spot, S&P 500, real 10-year yield, broad dollar, Baa spread, breakeven inflation, and VIX. Derive the real-yield change from the nominal yield change minus the breakeven change.
- Estimate instrument exposures over the prior three calendar years by default. Form the seven-by-seven matrix using SPY, IEF, UUP, USO, IGHG, TIP, and VIXY. Solve for one unit of each target with zero modeled sensitivity to the other six drivers. For the three new knobs, the displayed training units are +1 bp of P&L per 1 bp of wider credit spreads or breakevens, and +1% of P&L per one-point VIX increase.
- Fit the standalone baskets without COP in the sizing target. Normalize each starting trade to the same target exposure. Skip a quarter for all policies if either regression lacks rank, a starting target beta is too small to normalize, or the row-scaled solve exceeds the configured condition limit. List skipped quarters in the report. Freeze weights until the next quarter.
- Compare standalone target betas, annualized volatility of the summed off-target contributions, maximum gross notional, and modeled cost. Report the normalized positions used in the final held-out quarter.
- Scale the three knobs separately to offset the corresponding estimated COP betas. Compare the unhedged holding, each simple and pure hedge, the combined versions, the original Iteration 5 pure combined hedge, and a portfolio targeting all six non-oil drivers. Calculate the Iteration 5 sizing with its original four-driver model on the common dates. Evaluate all policies with the seven-driver model and net positions across legs before charging costs.
- Report signed oil retention, annualized risk attributed to the six non-oil drivers, unexplained volatility, maximum gross hedge, cumulative trading and borrow costs, and the worst net week. The exact solve has no gross-notional or margin budget. ETF roll and tracking differences enter through fund returns. Use available historical closes and exclude publication-lag and vintage adjustments.

## Baseline run

The run used 300 held-out weeks from April 2020 through December 2025, with no skipped quarters. The fitted baskets lowered standalone off-target volatility from 0.46% to 0.31% for credit, 0.08% to 0.07% for inflation, and 7.63% to 4.12% for volatility. The fitted volatility basket reached 404% gross per normalized unit.

The full six-driver hedge retained 98.88% of COP's estimated oil sensitivity and cut measured unwanted risk by 62.99%. The Iteration 5 comparator retained 99.67% and cut unwanted risk by 61.66% under the same seven-driver evaluation. The six-driver hedge reached 570% peak gross notional, versus 268% for the comparator. The pure macro-only combination reduced unwanted risk by 39.83%, versus 55.08% for the simpler macro combination.

## Gross notional cap

At each quarterly calibration, sum the absolute values of the seven net hedge positions per dollar of original COP capital. If that sum exceeds the cap, multiply every hedge leg by the cap divided by the sum. This preserves the zero training-period oil beta and reduces the six offsets proportionally. The cap applies to quarterly constant-dollar targets and excludes the original COP position.

| Gross cap | Annualized unwanted risk | Unwanted risk reduction | Oil retention |
| --- | ---: | ---: | ---: |
| 100% | 9.17% | 25.52% | 99.85% |
| 200% | 6.30% | 48.81% | 99.65% |
| 268% | 5.26% | 57.30% | 99.38% |
| Uncapped | 4.56% | 62.99% | 98.88% |

All four rows use the same 300 held-out weeks. The 268% cap is near the Iteration 5 comparator's 267.59% realized peak gross. Set the caps in `projects.cop_spy_comparison.macro_factors.gross_caps`. This experiment keeps the relative weights of the six offsets fixed.

## Run

```sh
uv run --locked python -m scripts.retrieve_data
uv run --locked --package cop-spy-comparison python -m scripts.compare_cop --macro-factors
```

The default report is `outputs/iteration_6/cop_macro_factor_comparison.md`. Inputs are stored under the existing ignored data directory. If the FRED CSV endpoint is unavailable, its [public series tables](https://fred.stlouisfed.org/data/BAA10Y) can supply the same observations. The retrieval module's `parse_data_table` helper converts saved table pages to dated values for the standard `date,value` CSV format.
