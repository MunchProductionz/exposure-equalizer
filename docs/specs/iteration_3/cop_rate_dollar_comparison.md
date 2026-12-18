# Iteration 3 implementation spec

Compare no, half, and full hedges on ConocoPhillips (COP) for two individual
targets. Use IEF for the 10-year Treasury yield and UUP for the broad dollar.
Show how much conditional oil exposure each policy retains and how much of its
target exposure it suppresses. Run the two comparisons separately.

## Inputs and model

Reuse the comparison workspace project and the existing daily CSVs. Use the
adjusted closes for COP, IEF and UUP. Keep the iteration-two reference basis
of WTI spot changes in USD per barrel, S&P 500 price returns, 10-year Treasury
yield changes in basis points, and broad dollar index returns. Use DTB3 for
the same prior-week cash approximation. Retain the EOG/FANG series on the
common calendar so the separate peer-spread result can still be reported.

Both comparisons use the same complete Friday-ending weekly input calendar.
Use adjacent weeks, the existing three-year training window and quarterly
walk-forward sizing, and the existing illustrative trading and borrow costs.
Use only returns from before the test quarter to select its weights. Keep the
reference calendar and cost assumptions consistent with iteration two.

## Sizing and evaluation

| Candidate trade | Target coefficient |
| --- | --- |
| IEF | Weekly 10-year yield change, in basis points (FRED DGS10) |
| UUP | Weekly broad dollar index return (FRED DTWEXBGS) |

For each candidate, fit COP and the candidate fund jointly against all four
reference series with an intercept and a separate response for each asset.
Size the signed fund weight per dollar of original COP capital as
`-fraction × COP target beta / fund target beta` for fractions 0, 0.5 and 1.
The fitted signs determine whether the trade is long or short. In particular,
IEF's duration can give it a negative yield beta. Skip a quarter for all three
policies of a candidate if its training fit is rank deficient or its target
beta is near zero. Use the same held-out weeks for each candidate and its
unhedged baseline. Show each candidate's dates, week count and skipped quarters.

Refit exposures on the pooled held-out weekly net excess P&L. Report the signed
oil beta and oil retention (`hedged oil beta / unhedged oil beta`), signed target
beta, target suppression (`1 − |hedged target beta| / |unhedged target beta|`),
and average signed fund weight for all three policies. Omit ratios with
near-zero baselines. Keep negative ratios and retention above 100% visible.
Carry over the performance and separate peer-spread summaries from iteration
two. A requested full hedge targets zero exposure at sizing time.

## Run and verification

Keep the existing SPY command, settings and report behavior. Reuse its weekly
data, sizing, evaluation and report code for the new comparisons. Put the new
fund symbols and separate report path in `configs/base.yaml` and validate them
with Pydantic after any named experiment override. Use no new dependency or
network retrieval.

Run `uv run --locked --package cop-spy-comparison python -m scripts.compare_cop
--rate-dollar` and write `outputs/iteration_3/cop_rate_dollar_comparison.md`.
Keep tests focused on selecting the correct target coefficient and preserving
the sign of the trade. Verify the original SPY command and both new comparisons
against the existing local data.
