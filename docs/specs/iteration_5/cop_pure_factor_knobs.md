# Iteration 5 — COP pure-factor knobs

Build reusable market, 10-year yield, and broad-dollar baskets. Compare each basket with its original SPY, IEF, or UUP hedge and compare the combined policies on the exact weekly marks and held-out quarters used in [iteration 4](../iteration_4/cop_combined_hedge.md).

## Inputs and calibration

- Reuse the COP pilot's four references and aligned weekly excess returns. Add USO adjusted-close returns as a fourth trade. USO is an oil futures fund proxy and the oil driver remains the weekly dollar change in spot WTI.
- Require the added fund to cover the existing weekly marks. Preserve the original three-fund eligibility checks and lookback. If a quarter eligible for the original comparison cannot support the four-fund solve, fail with the affected week so the baseline period remains explicit.
- Each quarter, use the preceding three calendar years by default and fit the four reference exposures of each fund. In oil, market, yield, and dollar row order, construct a four-by-four fund exposure matrix with columns SPY, IEF, UUP, and USO. Apply the existing row-normalized condition limit.
- Solve for three baskets using only fund exposures. Give each basket a positive unit of its named sensitivity and zero for the other three, including oil. A unit is one percentage point of portfolio return per 1% market or dollar move, or one basis point of portfolio return per 1 bp yield move. This is a calibration target for the training period.

## Held-out comparison

- Freeze weights in each test quarter. Evaluate each standalone basket and the matching raw ETF at the same training-period target unit. Report net held-out sensitivities for all four drivers and cumulative modeled costs.
- For the COP comparison, scale each basket by the opposite of COP's estimated target beta in basket units. Test half and full sizes. For the pure combined hedge, sum the three positions before applying costs. Retain the unhedged baseline, all six raw ETF policies, and the original half and full combined policies.
- Pool the same held-out weeks for every policy. Refit exposures for evaluation, and report signed oil retention relative to unhedged COP, absolute oil beta, other realized betas, unwanted risk, unexplained volatility, worst weekly return, signed holdings, gross notional, and costs. Use the existing cost and cash conventions.
- Treat the baskets as pure only relative to the fitted factor model. USO can diverge from spot WTI and future sensitivities can shift. The exact solve imposes no separate capital or margin budget. The reported trading and borrow costs use the pilot's illustrative rates.

## Run

```sh
uv run --locked --package cop-spy-comparison python -m scripts.compare_cop --pure-factor
```

The default report is `outputs/iteration_5/cop_pure_factor_comparison.md`. The existing YAML experiment mechanism can override `projects.cop_spy_comparison.pure_factor`.
