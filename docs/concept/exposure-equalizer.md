# The exposure equalizer

## Brief for the implementing agent

Build a tool that lets an investor say, “I want to own X for these three reasons. Show me how to reduce my exposure to everything else you can measure, and tell me how much of my original bet I give up.”

**The objective is to maximize desired exposure per unit of unwanted risk.** Start by measuring that trade-off for a few understandable choices. Let the investor decide which trade-off to accept. Leave automated optimization and leverage for later.

The first useful output is a table showing what changes when the investor turns one knob. For example, “Across past test periods, how much oil sensitivity did I typically keep when I hedged half my market exposure? What happened during crashes?”

## What a knob means

Keep three things distinct.

- **Driver** — the economic or market movement the investor cares about, such as a change in oil prices.
- **Reference series** — the observable ruler used to measure that movement, such as the return on a specified rolling crude futures index.
- **Knob** — a trade or small basket designed to change sensitivity to that driver, such as a position in crude futures. Its effect on every measured driver is visible.

The **basis** is the working set of reference series. It can be incomplete and correlated. Its value comes from how reliably the investor can change exposures in practice. There is no need to discover a unique set of fundamental causes first.

For each driver, offer **Keep**, **Reduce by 50%**, or **Target zero**, plus a custom percentage. Keep means “preserve this exposure as far as possible.” Target zero is a request. Always display the estimated result beside the request. Leave unmeasured risk visible as **unexplained**. Never silently call it skill, alpha or company-specific performance.

## Start with one investment and four knobs

Use a listed oil producer as the first test case. Assume the investor wants oil exposure and believes this producer will outperform its peers. They want less broad equity, interest-rate and dollar exposure. The following USD-based choices are illustrative.

| Driver | Reference series | First candidate trade |
|---|---|---|
| Crude oil | Rolling WTI futures excess return | WTI futures |
| Broad equities | Broad US equity index excess return | S&P 500 futures |
| Long-term US yields | Weekly change in the 10-year Treasury yield, in basis points | Treasury futures, with a short position for positive exposure to rising yields |
| US dollar | Return on a specified dollar basket | Dollar index futures |

The four knobs measure only part of this thesis. To test **outperformance versus peers**, also show the producer’s return relative to a fixed, investable peer basket excluding the producer. If using a peer short as a hedge, measure its oil exposure too. It may remove much of the oil bet. If the investor wants both bets, show them separately.

For every trade, record its direction, size, contract multiplier, currency, roll rule and costs. Express its profit or loss per unit of original investment capital. Keep that denominator fixed when comparing portfolios. Include dividends, cash and financing consistently. A futures margin deposit is a poor measure of economic exposure.

## How to turn a knob

1. **Measure the starting exposures.** As a simple default, use three years of aligned weekly observations. Regress the investment’s excess returns on all four reference series together, with an intercept. Fit the same model to each candidate trade. Each coefficient estimates sensitivity per unit of that driver while holding the other measured drivers fixed.
2. **Build a small table.** Each row is a trade, each column a driver. Read across a row to see spillovers. A trade identical to a reference series has unit exposure to itself and zero to the others by construction in a full-rank model. That bookkeeping identity says nothing about how it behaves during a real oil shock.
3. **Size one hedge.** Divide the requested change in the target exposure by the trade’s sensitivity to that driver. Skip the trade if the sensitivity is near zero or its sign is unreliable.
4. **Update every column.** Add the trade’s full exposure row multiplied by its size to the current portfolio exposures. Show the result before the investor accepts another adjustment.
5. **Repeat for the next knob.** Recheck earlier targets after each change. If two knobs repeatedly undo each other, flag the conflict and show partial hedges. Avoid forcing a solution with large offsetting trades.

For a recurring spillover, try one simple improvement. Pair the primary trade with a second trade that offsets the largest unwanted side effect. Remeasure the pair, normalize it to one unit of its intended exposure and compare it with the original trade on fresh data. Keep the simpler version unless the pair demonstrably helps.

## Worked example — how much oil exposure survives?

Assume a $100 holding. The table shows hypothetical dollar responses to a 1% rise in each reference series, holding the other fixed. For clarity, only two drivers are shown. The hedge is a broad equity fund that differs from the market reference.

| Position | Oil +1% | Market +1% |
|---|---:|---:|
| Original $100 holding | +$1.00 | +$1.20 |
| Candidate fund, per $100 long | +$0.20 | +$1.00 |
| Holding plus $60 short in fund | +$0.88 | +$0.60 |
| Holding plus $120 short in fund | +$0.76 | $0.00 |

To halve market sensitivity, the requested change is −$0.60. Divide by +$1.00 per $100 of fund exposure. The result is −0.60 units, or a $60 short. Oil sensitivity falls by $0.12.

**The half hedge keeps 88% of estimated oil sensitivity and removes 50% of estimated market sensitivity.** The full hedge keeps 76% and removes 100% in this calibration. It also raises gross exposure to $220 per $100 of capital. Show funding, margin and shorting requirements even with optional leverage disabled.

Correlation creates a second effect. If oil and equities both fall 10%, the two-driver model implies a $22 loss before hedging and a $14.80 loss with the half hedge. The investor experiences about 67% of the original loss even though the portfolio retains 88% of its conditional oil sensitivity. **Report both numbers.** A joint event and an isolated sensitivity answer different questions.

## Score the trade-off

Use the same reference definitions and dates for the original and adjusted portfolios.

| Question | Measure |
|---|---|
| How much of each desired bet survived? | Signed retention = adjusted sensitivity / original sensitivity |
| How much of each unwanted exposure disappeared? | Suppression = 1 − absolute adjusted sensitivity / absolute original sensitivity |
| How much unwanted risk remains overall? | Volatility of the combined return attributed to unwanted drivers |
| What did the model miss? | Volatility and worst loss of the unexplained return, alongside total portfolio losses and costs |

Flag sign reversals. Negative suppression means exposure grew. When the original sensitivity is close to zero, show absolute changes and omit the ratio.

For one desired driver, a simple comparison score is the desired sensitivity in the intended direction times the driver’s typical move, divided by unwanted risk. For several desired drivers, freeze the investor’s intended mix before testing. Form a reference return from that mix and measure the portfolio’s desired component along it.

A compact implementation uses the following quantities over a common evaluation window. Use weights and sensitivities known before each observation.

```text
T = return series of the intended mix of desired drivers
D = sum of estimated desired sensitivities × their corresponding driver moves
U = sum of estimated unwanted sensitivities × their corresponding driver moves

desired exposure in return units = cov(D, T) / stdev(T)
score = desired exposure in return units / stdev(U)
```

Summing the unwanted contributions before measuring volatility accounts for correlation among them. By default, use the original desired sensitivities as the intended mix. Keep individual retention figures visible so one large bet cannot hide the loss of another. If either denominator is tiny, mark the score unreliable. A score can look excellent while unexplained losses grow. Reject that interpretation and inspect the losses.

## Test whether the knobs actually work

Start with three portfolios held side by side. Use the original holding, a half hedge and a full hedge. Compare against the same starting capital and include costs.

1. **Walk forward.** Estimate exposures using the prior three years, freeze hedge sizes for the next quarter, then roll forward. Save the returns actually produced by those positions. Never use information from the test quarter to choose its trades.
2. **Measure realized sensitivity.** Pool the held-out weekly returns for each policy and refit the same small regression for evaluation only. Also measure it over longer subperiods with enough observations, such as rolling two-year windows. Report median retention and suppression, their 10th–90th percentile range and the worst window. Overlapping windows are descriptive, not independent trials.
3. **Replay events.** Choose event definitions before inspecting hedge results. Include oil supply shocks, broad equity sell-offs, rate surprises and joint crashes. Show original return, hedge profit or loss, adjusted return and costs. Include rallies as well as losses. Use independently identified surprises where available, such as the [San Francisco Fed’s monetary policy surprises](https://www.frbsf.org/research-and-insights/data-and-indicators/monetary-policy-surprises/).
4. **Check the interpretation.** Does a stronger market hedge generally reduce sensitivity to broad sell-offs? How much participation survives during oil-specific moves? If oil and equities almost always move together in the sample, label their separate effects uncertain. A regression or a single event cannot establish causality.
5. **Reserve a final period.** If comparing alternative knobs or bases, keep the asset, investor intent, event definitions, evaluation rulers and cost assumptions fixed. Change one element at a time. Use the final period once after choosing the design.

A useful knob produces a reasonably predictable progression from no hedge to half to full. If it works on average but reverses in crises, show that failure prominently. A loss driven by an intentionally retained exposure can be consistent with success.

## Scope and extensions

**First version:** one liquid investment, four drivers, simple linear estimates, manual hedge fractions and one before-and-after report. Add a driver when a recurring unexplained risk matters to the investor and a plausible trade can address it. PCA can later serve as a benchmark for shared variation. It is unnecessary for operating the knobs.

**Other assets:** the same interface can describe property, private businesses or portfolios. For infrequently valued assets, use cash-flow scenarios or clearly labeled proxies. Do not interpret stale appraisals as evidence of low sensitivity. Where the evidence is weak, show “unknown.”

**Optional leverage module:** only after validating the unscaled portfolio, allow proportional scaling to restore a chosen sensitivity. In the full-hedge example, multiplying both legs by 1 / 0.76 ≈ 1.32 restores the estimated oil sensitivity. It also scales estimation errors, residual risk and capital requirements. Proportional scaling alone leaves the exposure-to-unwanted-risk ratio unchanged before costs. It cannot restore a guaranteed return or improve the underlying hedge.

The first version is complete when the investor can answer three questions from one report. **What did I keep? What did I remove? When did the hedge fail?**
