# Iteration 4 implementation spec

Compare a combined SPY, IEF, and UUP hedge for COP with the three
individual hedges and unhedged COP. Use the existing local data and run
every policy over the same held-out weeks.

## Inputs and sizing

Reuse the COP comparison workspace project, adjusted closes, the four
existing reference series, and DTB3 for the cash approximation. Align COP,
SPY, IEF, UUP, EOG, FANG, and the reference series on one complete weekly
calendar using the existing rules. Keep the three-year lookback, quarterly
rebalancing, and constant-dollar assumptions from iterations 2 and 3.

1. For each eligible quarter, fit COP and the three funds on the same prior
   weekly returns. Use OLS with an intercept and all four reference
   movements. Build a 3-by-3 matrix from the fund coefficients with
   market, yield, and dollar exposures as rows and SPY, IEF, and UUP as
   columns. The off-diagonal coefficients capture spillovers.
2. Solve `fund_exposures @ weights = -cop_exposures` on the three unwanted
   exposures for the full combined hedge. Use half those weights for the
   half combined hedge. For each individual hedge, use its existing scalar
   sizing rule for half and full. All weights are signed notionals per unit
   of original COP capital. The oil coefficient is measured in evaluation.
3. Skip a quarter for all policies if the training fit lacks full rank,
   an individual hedge's absolute target coefficient is at or below the existing floor,
   or the combined fund matrix is singular or poorly conditioned. Check
   conditioning after dividing each row by its Euclidean norm so the
   check does not depend on reference units. Configure the maximum condition
   number in YAML. Freeze the weights over the held-out quarter. Charge the
   existing trading and borrow costs per leg, from zero initial hedge
   holdings and the prior evaluated weights thereafter.

## Evaluation and report

- Use one unhedged row, half and full rows for each individual fund, and
  half and full combined rows. Refit each policy's net excess P&L against
  the same four drivers using their pooled held-out weeks. Use these
  coefficients for retrospective attribution only. Quarterly sizing uses
  the preceding training window.
- Report signed oil retention relative to unhedged COP and annualized
  unwanted risk. For each held-out week, multiply the realized market,
  yield, and dollar moves by their respective fitted policy coefficients.
  Sum the three contributions before taking the sample standard deviation
  across weeks and multiplying by the square root of 52. Report absolute
  annualized risk and its percentage reduction from unhedged COP. Leave
  ratios unavailable when their baseline magnitude is at or below the
  configured coefficient floor.
- Show the evaluation period and number of skipped quarters, average
  signed weights by fund, and maximum gross hedge notional. Also show
  unexplained volatility and the worst net weekly excess return so a
  reduction in attributed risk is visible alongside the rest of the result.
  The combined solve targets three exposures without optimizing oil
  retention or setting a capital or margin budget.

## Run and verify

Add `--combined` to `scripts.compare_cop` and put the report destination and
condition limit in the validated YAML settings. Default the destination to
`outputs/iteration_4/cop_combined_hedge.md`. Keep the existing SPY and
`--rate-dollar` commands and reports. Use no new dependencies or retrieval.

Run `uv run --locked --package cop-spy-comparison python -m scripts.compare_cop
--combined`. Keep tests small. Verify an off-diagonal solve and that the
unwanted risk calculation retains covariance between contributions. Run the
new and existing commands against the local CSVs.
