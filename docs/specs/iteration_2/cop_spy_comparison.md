# Iteration 2 implementation spec

Compare no, half, and full SPY hedges on a USD position in ConocoPhillips
(COP). Measure how much conditional oil sensitivity survives, report the
realized market sensitivity, and show COP versus EOG/FANG separately.

## Project and inputs

Create a uv workspace member at `src/cop_spy_comparison/` with its own package
and dependencies. Reuse the root configuration loader. Put project settings
under `projects.cop_spy_comparison` in `configs/base.yaml` and validate that
section in the comparison project after an optional named YAML override.
The comparison uses NumPy for least squares and the existing local CSVs.

Run from the repository root with
`uv run --locked --package cop-spy-comparison python -m scripts.compare_cop`.
Write a compact Markdown report to `outputs/iteration_2/cop_spy_comparison.md`
by default and print its path. Use `retrieval.output_dir` as the input directory.
The command should fail with a clear message if an input is missing or invalid.

## Weekly observations

- Use Yahoo adjusted closes for COP, SPY, EOG, and FANG, and FRED daily
  levels for WTI spot, SP500, DGS10, DTWEXBGS, and DTB3. Use the latest common
  observation date in each Friday-ending week. Use complete weeks only and
  calculate changes between consecutive weekly marks to avoid spanning gaps.
- The four simultaneous regressors are WTI change in USD per barrel,
  S&P 500 price return, 10-year Treasury yield change in basis points, and
  broad dollar index return. Use decimal returns in the calculations.
- For each tradable series, subtract an approximate weekly cash return from its
  adjusted-close return. Use the previous mark's annualized three-month bill
  quote divided by 100 and by 52. A short SPY position earns the corresponding
  cash offset through its signed excess return. DTB3 is a discount-rate proxy.
- Calculate the peer spread as COP's weekly return minus the mean of EOG's and
  FANG's weekly returns. The peers start each week at equal weights and exclude
  COP. The cash approximation cancels from the spread.

## Walk-forward comparison

1. At each calendar quarter, fit COP and SPY separately by OLS with an
   intercept and all four regressors. Use the preceding three calendar years
   of weekly returns and wait for coverage back to the first Friday in that
   lookback. Assign
   returns to quarters by their Friday labels. Use only returns with Friday
   labels before the test quarter for sizing.
2. Per dollar of original COP capital, set the SPY weight to
   `-fraction × COP market beta / SPY market beta`, with fractions 0, 0.5,
   and 1. Keep each target weight fixed through its test quarter. Skip a
   quarter for every policy if the training fit lacks full rank or the SPY
   market beta is too close to zero, and report the number skipped.
3. Model weekly excess P&L per dollar of original COP capital as COP excess
   return plus the signed SPY weight times SPY excess return, less hedge
   costs. Use constant-dollar target weights as an approximation. Charge one
   illustrative trading cost on absolute SPY weight changes at the first
   observed week of each test quarter, from a starting SPY weight of zero.
   Charge an illustrative weekly borrow cost on short SPY notional. Put both
   rates and the coefficient floor in YAML. Exclude intra-quarter rebalancing
   costs, liquidation cost after the last observation, and margin modeling.
4. Pool the common held-out weeks, then refit each policy's exposure using the
   same four regressors. Report the four realized sensitivities, signed oil
   retention relative to unhedged COP, and market suppression
   `1 − |hedged market beta| / |unhedged market beta|`. Show unavailable ratios
   when the baseline coefficient is near zero. Keep the sign visible for
   negative retention or suppression. Express realized oil exposure in
   portfolio return percent per USD 1/barrel, equity and dollar coefficients
   per 1% reference move, and yield exposure in return basis points per 1 bp.
5. Show the held-out period, number of weeks, average signed SPY weight, and
   worst net weekly excess return for each policy. Report the peer spread's
   mean weekly return and separate conditional oil sensitivity on the same
   dates. Peer returns do not enter hedge sizing or oil retention.

This comparison uses the downloaded historical series and approximate costs.
Publication lags, data vintages, statistical inference, crisis attribution,
and further candidate hedges are deferred. Keep the tests focused on temporal
separation in hedge sizing and the signed exposure or peer arithmetic.
