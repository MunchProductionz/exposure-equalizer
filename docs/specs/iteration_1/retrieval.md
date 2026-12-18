# Iteration 1 implementation spec

Build the retrieval layer for one historical case study. The case holds
ConocoPhillips (COP), seeks to retain oil sensitivity and COP's performance
relative to peers, and seeks to reduce broad equity, yield and dollar
sensitivity. A driver is the movement of interest, a reference series measures
it, and a candidate trade changes several sensitivities at once.

## Data sources

| Role | Reference series | Candidate trade |
| --- | --- | --- |
| Crude oil | FRED `DCOILWTICO`, WTI spot in USD per barrel | USO |
| US equity market | FRED `SP500`, S&P 500 price index | SPY |
| Long-term US yields | FRED `DGS10`, 10-year Treasury yield in percent | IEF, whose duration implies a short for positive exposure to rising yields |
| US dollar | FRED `DTWEXBGS`, nominal broad dollar index | UUP |

Download adjusted daily closes for COP, its two fixed peers EOG and FANG, and
the four candidate trades from Yahoo Finance. The peers exclude COP and give
the first report an investable equal-weight comparison. Download FRED
`DTB3` for an annualized short-rate proxy and retain its original percent
units. The funds simplify trade accounting to share positions in USD. USO
reflects its fund's futures holdings and roll, WTI spot is the oil reference,
and SP500 excludes dividends. UUP and the broad dollar reference also cover
different baskets. Treat each as a separate series and label the proxy choices
in the report. FRED carries a rolling 10 years of daily SP500 history, so
future downloads can have less coverage at the start of the configured window.

- FRED downloads and series definitions. [FRED CSV downloads](https://fred.stlouisfed.org/help/data/downloading/using-the-download-data-link/), [WTI spot](https://fred.stlouisfed.org/series/DCOILWTICO), [S&P 500](https://fred.stlouisfed.org/series/SP500), [10-year yield](https://fred.stlouisfed.org/series/DGS10), [broad dollar](https://fred.stlouisfed.org/series/DTWEXBGS), [three-month bill](https://fred.stlouisfed.org/series/DTB3).
- Adjusted exchange-traded histories and fund definitions. [Yahoo Finance historical data](https://finance.yahoo.com/quote/COP/history/), [USCF on USO](https://www.uscfinvestments.com/uso), [iShares on IEF](https://www.ishares.com/us/products/239456/ief-ishares-7-10-year-treasury-bond-etf), [Invesco on UUP](https://www.invesco.com/us/en/financial-products/etfs/invesco-db-us-dollar-index-bullish-fund.html).
- Independent event data for later rate-shock evaluation. [San Francisco Fed monetary policy surprises](https://www.frbsf.org/research-and-insights/data-and-indicators/monetary-policy-surprises/).

## Retrieval contract

- Put the two provider modules and shared retrieval I/O in the root
  `retrieval/` package. Keep typed configuration in `src/exposure_equalizer/`
  and make `scripts/retrieve_data.py` a thin runner. Invoke it from the root
  with `uv run --locked python -m scripts.retrieve_data`.
- Read the inclusive date bounds, series IDs, ticker symbols, output directory,
  and request timeout from validated YAML. Accept one named experiment override.
  Default to 2017 through 2025 so there are enough observations for a
  three-year fit and held-out quarters, including the 2020 stress period.
- Use FRED graph CSV and Yahoo Finance's daily chart data. Both were chosen
  for keyless access. Yahoo's chart endpoint has no public stability guarantee.
  Use the standard library for HTTP and CSV I/O. Requests use provider-specific
  user agents because a shared header produced FRED timeouts or Yahoo throttling
  during live checks.
- Write one daily CSV per series to `data/raw/fred/<series>.csv` or
  `data/raw/yahoo/<ticker>.csv`. The headers are `date,value` for FRED and
  `date,adjusted_close` for Yahoo. Preserve source units and omit missing
  observations instead of filling gaps. Sort by ISO observation date.
- Fetch and validate all series before writing, report failures with their
  provider and identifier, and replace each completed CSV atomically on rerun.
  Keep downloaded data out of Git. Verify the parsers with small offline
  examples and run the real command against both sources.

## Simplest first report after retrieval

Use a common weekly observation calendar and the last available observation
within each week. Keep weeks with all required inputs, and calculate weekly
changes only across adjacent complete weeks. Use percentage returns for the
equity and dollar references and a basis-point change for yields. Use the
USD-per-barrel change for spot oil so a zero or negative price does not break
the measure. For invested series, calculate adjusted-close returns and subtract
an explicitly labeled cash-return approximation using the prior observed
three-month bill rate. Compare COP separately with the equal-weight weekly
EOG/FANG return and show the peer spread's own oil sensitivity.

Start with a single broad-market adjustment. Use all four references in a
weekly regression with an intercept for COP and each candidate trade. Estimate
on the prior three years and size the SPY trade by dividing the desired equity
sensitivity change by SPY's fitted equity sensitivity. Skip an unstable or
near-zero sizing coefficient. Hold the unhedged, half-hedged and full-hedged
policies side by side over the next quarter, then repeat out of sample.
Track trade weights per dollar of original capital, financing, borrow and
trading costs under documented assumptions, and gross exposure.

Show the requested and realized exposure in all four columns. Report signed
oil retention, the separate peer-spread result, unwanted exposure suppression,
and volatility of the sum of unwanted return contributions. Also show
unexplained volatility and losses, total losses and costs, with flags for
sign reversals and ratios with small denominators. Estimate realized exposure
from the pooled held-out weekly returns of each policy, using the same four
references. Use preset stress windows to
show where hedges failed, and distinguish isolated sensitivity from outcomes in
joint sell-offs. Reserve a final evaluation period when comparing alternative
trades or reference series. Account for proxy choice, revised historical data
and publication lags before treating this as a point-in-time backtest. Regression,
hedge sizing, costs, event selection, reporting, optimization and leverage
are outside this retrieval implementation.
