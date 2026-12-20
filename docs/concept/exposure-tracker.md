# Exposure tracker

Use a common library of knobs across securities, sectors, and indexes. Each knob has a defined reference series, a standard instrument or basket, and an estimated sensitivity to each measured driver. The same knob can be applied to different holdings. Its trade size depends on the holding's exposure and the investor's target.

## Core knobs

| Exposure | What it captures | Standard knob candidate | COP pilot status |
| --- | --- | --- | --- |
| Equity market | Broad stock-market moves | A broad equity index future or ETF for the relevant market | SPY hedge implemented for U.S. equities |
| Interest rates | Moves in government bond yields | Government bond futures or ETFs by currency and maturity | IEF hedge implemented for long-term U.S. yields |
| Yield-curve slope | Changes in the gap between short- and long-term yields | Opposing short- and long-maturity government bond positions sized to offset parallel shifts | Pending |
| Currency | Exchange-rate moves against the investor's base currency | FX forwards or futures by currency, or a dollar-basket instrument for broad USD exposure | UUP hedge implemented for the broad U.S. dollar |
| Commodities | Broad commodity moves or moves in a named commodity | Diversified commodity futures basket or futures on the named commodity | Crude oil sensitivity measured. WTI knob pending. |
| Credit spreads | Changes in the extra yield corporate borrowers pay over government bonds | Corporate bond index position paired with an opposing duration-matched government bond position | Investment-grade proxy backtested in Iteration 6 |
| Inflation compensation | Changes in the spread between nominal and inflation-linked government yields | Inflation-linked government bonds paired with opposing duration-matched nominal bonds | TIP-led basket backtested in Iteration 6 |
| Equity volatility | Changes in expected stock-market volatility | Volatility index futures for the relevant equity market, such as VIX futures for U.S. equities | VIXY-led basket backtested in Iteration 6 |

### Existing SPY, IEF, and UUP hedges

The COP pilot fits all four drivers together and sizes each ETF using its target sensitivity. Each raw ETF can still carry exposure to the other drivers. [SPY backtest](../specs/iteration_2/cop_spy_comparison.md) · [IEF and UUP backtests](../specs/iteration_3/cop_rate_dollar_comparison.md)

| Exposure | Driver benchmark | Trading instrument | Implemented for COP | Standalone pure-factor candidate |
| --- | --- | --- | --- | --- |
| U.S. equity market | Weekly S&P 500 price return ([SP500](https://fred.stlouisfed.org/series/SP500)) | **SPY**, benchmarked to the S&P 500. [State Street](https://www.ssga.com/us/en/individual/etfs/state-street-spdr-sp-500-etf-trust-spy) | A signed SPY position sized to offset half or all of the estimated market beta. | Start with SPY. Fit IEF and UUP offsets for any yield and dollar sensitivities, and scale the result to a unit market beta. |
| Long-term U.S. yields | Weekly change in the nominal 10-year Treasury yield, in basis points ([DGS10](https://fred.stlouisfed.org/series/DGS10)) | **IEF**, benchmarked to the ICE US Treasury 7–10 Year Bond Index. [iShares](https://www.ishares.com/us/products/239456/ishares-710-year-treasury-bond-etf) | A signed IEF position sized to offset half or all of the estimated yield beta. | Start with IEF. Fit SPY and UUP offsets for market and dollar sensitivities. Set the sign and scale so the knob has a unit positive beta to rising yields. |
| Broad U.S. dollar | Weekly return on the Fed's Nominal Broad U.S. Dollar Index ([DTWEXBGS](https://fred.stlouisfed.org/series/DTWEXBGS)) | **UUP**, which uses U.S. Dollar Index futures. Its fund benchmark uses a different currency basket from DTWEXBGS. [Invesco](https://www.invesco.com/us/en/financial-products/etfs/invesco-db-us-dollar-index-bullish-fund.html) | A signed UUP position sized to offset half or all of the estimated broad-dollar beta. | Start with UUP. Fit SPY and IEF offsets for market and yield sensitivities, and scale the result to a unit broad-dollar beta. If its dollar sensitivity is unstable, test a currency-forward basket closer to the Fed benchmark. |

**Fit each knob independently of COP.** Reuse the pilot's three-by-three ETF exposure matrix. For each knob, solve for one unit of its target beta and zero beta to the other two drivers in that matrix. The [combined COP backtest](../specs/iteration_4/cop_combined_hedge.md) already solves with this matrix, using COP's three unwanted exposures as the targets. The regression also estimates WTI sensitivity for evaluation. To control oil exposure as well, add an independent candidate such as WTI futures and include oil as a zero-beta target for each knob if the expanded matrix supports stable weights.

**Test each candidate against its raw ETF.** Use prior data to fit the weights, freeze them for the next quarter, and compare the two trades at the same target sensitivity. Report how much target sensitivity survives, how much market, yield, dollar, or oil exposure remains outside the target, and the added trading and borrow costs. Then test the basket as a COP hedge on the same held-out weeks.

[Iteration 5](../specs/iteration_5/cop_pure_factor_knobs.md) implements this comparison with USO as the fourth trade and oil as a zero-beta target. It compares standalone baskets and COP hedge policies on the same weeks as the three-fund pilot.

### U.S. pure-factor knob candidates

The **driver benchmark** measures a risk factor. The **trading instruments** provide positions with observable returns. The **pure-factor knob** is a predefined basket of those positions, sized to target one unit of sensitivity to its driver and near-zero sensitivity to the other modeled drivers. The same basket can be used across holdings, with a different position size for each. [MSCI on pure factor portfolios](https://www.msci.com/research-and-insights/paper/risk-and-return-of-factor-portfolios)

| Exposure | Driver benchmark | Trading instruments | Pure-factor knob construction |
| --- | --- | --- | --- |
| Credit spreads | Weekly change in the ICE BofA US High Yield Index Option-Adjusted Spread, in basis points. [FRED BAMLH0A0HYM2](https://fred.stlouisfed.org/series/BAMLH0A0HYM2) | **HYHG** tracks the FTSE High Yield (Treasury Rate-Hedged) Index. CME **DHY** tracks the Bloomberg U.S. Corporate High Yield Very Liquid Duration Hedged Index. [HYHG](https://www.proshares.com/our-etfs/strategic/hyhg) · [DHY](https://www.cmegroup.com/markets/interest-rates/credit) | Start with either duration-hedged credit position. Fit a broad-equity overlay for residual market sensitivity and test whether adding a volatility or Treasury leg improves the fit. Set the sign and scale so one unit has positive sensitivity to spread widening. |
| Inflation compensation | Weekly change in the 10-year breakeven rate, in basis points. It reflects expected inflation, inflation risk premiums, and liquidity effects. [FRED T10YIE](https://fred.stlouisfed.org/series/T10YIE) · [Federal Reserve](https://www.federalreserve.gov/data/yield-curve-tables/feds200805_1.html) | Use TIPS and nominal Treasuries near the same maturity. ETF or futures proxies are **TIP** against **IEF** or CME **ZN**. TIP tracks the ICE U.S. Treasury Inflation Linked Bond Index. IEF tracks the ICE US Treasury 7–10 Year Bond Index. [TIP](https://www.ishares.com/us/products/239467/ishares-tips-bond-etf) · [IEF](https://www.ishares.com/us/products/239456/ishares-710-year-treasury-bond-etf) · [ZN](https://www.cmegroup.com/markets/interest-rates/us-treasury/10-year-us-treasury-note) | Start long TIPS and short nominal Treasuries. Match the legs by the dollar value of a one-basis-point yield move (DV01), using similar maturities to limit curve exposure. Fit and scale the basket for positive sensitivity to wider breakevens and low sensitivity to real yields and the other drivers. [DV01 sizing](https://www.cmegroup.com/trading/interest-rates/calculating-the-dollar-value-of-a-basis-point.html) |
| Equity volatility | Weekly change in spot VIX, in index points. VIX measures 30-day S&P 500 implied volatility. [Cboe](https://www.cboe.com/tradable-products/vix/) | **VIXY** or Cboe **VX** futures. The S&P 500 VIX Short-Term Futures Index benchmarks the rolling trade. [VIXY](https://www.proshares.com/our-etfs/strategic/vixy) · [VX](https://www.cboe.com/tradable_products/vix/vix_futures/specifications) · [S&P futures index](https://www.spglobal.com/spdji/en/indices/indicators/sp-500-vix-short-term-index-mcap/) | Start with VIXY or a daily roll from the first to the second monthly VX contract to maintain roughly one month to expiration. Fit a broad-equity overlay to reduce market sensitivity, then scale for positive sensitivity to a rise in spot VIX. |

**Fit the knobs before sizing them for a holding.** Estimate all instrument sensitivities jointly against the same reference set, then choose basket weights that reach the target sensitivity and minimize spillovers at reasonable trade sizes. When estimating inflation compensation alongside rates, use real yields as the rate driver at that tenor. The corresponding nominal yield is already the sum of the real yield and breakeven. If sensitivities are too unstable or offsetting positions become too large, keep the simpler trade and record its measured spillovers.

**Test on held-out periods.** Refit using only prior data and freeze the basket weights for each evaluation period, with any contract roll following its predefined rule. Compare the fitted basket with its starting trade on target sensitivity, off-target sensitivities, and implementation costs. Check rate and credit shocks for the credit knob, real-yield and breakeven moves for inflation, and equity sell-offs and calm markets for volatility. Once a candidate passes, test the separately sized hedge against the unhedged holding using the [investment-specific workflow](#investment-specific-analysis).

FRED supplies only three years of the high-yield spread series. A longer credit backtest needs history from the source. [FRED series notes](https://fred.stlouisfed.org/series/BAMLH0A0HYM2)

## Additional exposures

| Exposure | What it captures | Candidate approach | COP pilot status |
| --- | --- | --- | --- |
| Industry | Moves shared by companies in a sector after accounting for broader drivers | Standard sector index or basket paired with positions that offset its broad-market and other measured exposures | EOG/FANG peer spread reported. Sector knob pending. |
| Equity styles | Returns associated with value, size, or momentum | A separate diversified long/short factor basket for each style | Pending |
| Market liquidity | Changes in the cost or difficulty of trading | Research candidate using matched baskets with different trading liquidity | Pending |
| Growth surprises | Economic activity coming in stronger or weaker than expected | Research candidate pairing cyclical and defensive equity baskets | Pending |

[Iteration 6](../specs/iteration_6/cop_macro_factor_knobs.md) backtests all three macro knobs. It uses the longer public Baa–Treasury spread with IGHG for the credit case, TIP for inflation compensation, and VIXY for volatility. The high-yield benchmark and instruments above remain candidates.

## Sector tree

Use a predefined tree alongside the core knobs. Select a whole sector to target it as a group, or expand it to target individual subsectors. For a partial selection, use separate reference baskets for the selected branches and the rest of the sector so their targets can be set independently.

For example, expand **Technology**, set **Semiconductors** to reduce, and set **Technology excluding Semiconductors** to keep. Estimate both sensitivities alongside the core drivers. Size the selected knobs together and check how much of the remaining tech exposure the semiconductor hedge would remove.

### U.S. sector benchmarks and ETFs

The State Street Select Sector SPDR ETFs cover all 11 GICS sectors within the S&P 500. Use the benchmark's total-return series to measure exposure and the ETF return to backtest the trade. [ETF lineup](https://www.ssga.com/us/en/intermediary/capabilities/equities/sector-investing/select-sector-etfs) · [S&P index methodology](https://www.spglobal.com/spdji/en/documents/methodologies/methodology-sp-us-indices.pdf)

| GICS sector | ETF | Benchmark index |
| --- | --- | --- |
| Communication Services | XLC | Communication Services Select Sector Index |
| Consumer Discretionary | XLY | Consumer Discretionary Select Sector Index |
| Consumer Staples | XLP | Consumer Staples Select Sector Index |
| Energy | XLE | Energy Select Sector Index |
| Financials | XLF | Financial Select Sector Index |
| Health Care | XLV | Health Care Select Sector Index |
| Industrials | XLI | Industrial Select Sector Index |
| Information Technology | XLK | Technology Select Sector Index |
| Materials | XLB | Materials Select Sector Index |
| Real Estate | XLRE | Real Estate Select Sector Index |
| Utilities | XLU | Utilities Select Sector Index |

### Industry groups and narrower examples

All 25 GICS industry groups are represented below. An ETF can cover an entire group, a narrower slice, or an overlapping theme. The scope column shows where the benchmark differs from the intended branch. A dash indicates a reference-only example or a branch to build from constituents. [GICS hierarchy](https://www.msci.com/indexes/index-resources/gics) · [S&P index and ETF directory](https://www.spglobal.com/spdji/en/documents/ticker-info-sheets/spdji-fa-us-listed-etfs.pdf)

| Sector | GICS industry group | ETF | Benchmark index | Scope |
| --- | --- | --- | --- | --- |
| Communication Services | Telecommunication Services | IYZ | [Russell 1000 Telecommunications RIC 22.5/45 Capped Index](https://www.ishares.com/us/products/239523/IYZ) | U.S. telecom proxy |
| Communication Services | Media & Entertainment | — | [MSCI World Media and Entertainment Index](https://www.msci.com/documents/10199/b0ff3346-448b-4b87-8d81-a935bfd089df) | GICS group across developed markets. Use U.S. constituents for a U.S.-only basket. |
| Consumer Discretionary | Automobiles & Components | DRIV | [Solactive Autonomous & Electric Vehicles Index](https://www.globalxetfs.com/funds/driv) | Global EV and autonomous-driving theme with technology and materials exposure |
| Consumer Discretionary | Consumer Durables & Apparel | XHB | S&P Homebuilders Select Industry Index | Homebuilding slice plus related suppliers |
| Consumer Discretionary | Consumer Services | PEJ | [Dynamic Leisure & Entertainment Intellidex Index](https://www.invesco.com/us/en/financial-products/etfs/invesco-leisure-and-entertainment-etf.html) | Leisure and entertainment theme that crosses sectors |
| Consumer Discretionary | Consumer Discretionary Distribution & Retail | XRT | S&P Retail Select Industry Index | Retail proxy that also includes staples |
| Consumer Staples | Consumer Staples Distribution & Retail | XRT | S&P Retail Select Industry Index | Cross-sector proxy. Use a custom basket for food, drug, and other staples retailers and distributors. |
| Consumer Staples | Food, Beverage & Tobacco | PBJ | [Dynamic Food & Beverage Intellidex Index](https://www.invesco.com/us/en/financial-products/etfs/invesco-food-beverage-etf.html) | Food and beverage theme, including related retailers |
| Consumer Staples | Household & Personal Products | — | [MSCI World Household and Personal Products Index](https://www.msci.com/documents/10199/8a77ac0c-389e-46fa-b57d-65b8d5b7b0de) | GICS group across developed markets. Use U.S. constituents for a U.S.-only basket. |
| Energy | Energy | XES | [S&P Oil & Gas Equipment & Services Select Industry Index](https://www.spglobal.com/spdji/en/indices/equity/sp-oil-gas-equipment-services-select-industry-index/) | Oilfield equipment, services, and drilling |
| Energy | Energy | XOP | [S&P Oil & Gas Exploration & Production Select Industry Index](https://www.spglobal.com/spdji/en/indices/equity/sp-oil-gas-exploration-production-select-industry-index/) | Exploration and production plus integrated producers and refiners |
| Energy | Energy | MLPA | [Solactive MLP Infrastructure Index](https://www.globalxetfs.com/funds/mlpa) | Midstream proxy limited to master limited partnerships |
| Financials | Banks | KBE | S&P Banks Select Industry Index | Broad bank proxy that can include diversified financial services and mortgage finance |
| Financials | Banks | KRE | S&P Regional Banks Select Industry Index | Regional banks |
| Financials | Financial Services | KCE | S&P Capital Markets Select Industry Index | Capital markets slice |
| Financials | Insurance | KIE | S&P Insurance Select Industry Index | Insurance proxy |
| Health Care | Health Care Equipment & Services | XHE | S&P Health Care Equipment Select Industry Index | Equipment and supplies slice |
| Health Care | Health Care Equipment & Services | XHS | S&P Health Care Services Select Industry Index | Providers and services slice |
| Health Care | Pharmaceuticals, Biotechnology & Life Sciences | XBI | [S&P Biotechnology Select Industry Index](https://www.spglobal.com/spdji/en/indices/equity/sp-biotechnology-select-industry-index/) | Biotechnology with eligibility for supplemental life sciences tools and services stocks |
| Health Care | Pharmaceuticals, Biotechnology & Life Sciences | XPH | S&P Pharmaceuticals Select Industry Index | Pharmaceuticals slice |
| Industrials | Capital Goods | XAR | S&P Aerospace & Defense Select Industry Index | Aerospace and defense slice |
| Industrials | Commercial & Professional Services | — | [MSCI USA Commercial Services & Supplies Index](https://www.msci.com/documents/10199/03a91bc4-86e2-42ee-8329-7db985c3a347) | U.S. commercial services slice. Add professional services separately for the full group. |
| Industrials | Transportation | XTN | S&P Transportation Select Industry Index | Broad U.S. transportation proxy |
| Industrials | Transportation | JETS | [U.S. Global Jets Index](https://usglobaletfs.com/fund/u-s-global-jets-etf/) | Global airline theme that also includes related companies |
| Information Technology | Software & Services | XSW | [S&P Software & Services Select Industry Index](https://www.ssga.com/us/en/individual/etfs/state-street-spdr-sp-software-services-etf-xsw) | Includes software and IT services, plus interactive home entertainment |
| Information Technology | Technology Hardware & Equipment | — | [S&P Technology Hardware Select Industry Index](https://www.spglobal.com/spdji/en/documents/methodologies/methodology-sp-select-industry-indices.pdf) | Hardware, storage, peripherals, and selected electronics. Use a custom basket for the full group. |
| Information Technology | Semiconductors & Semiconductor Equipment | XSD | [S&P Semiconductors Select Industry Index](https://www.spglobal.com/spdji/en/indices/equity/sp-semiconductors-select-industry-index/) | Semiconductors with eligibility for supplemental equipment stocks |
| Materials | Materials | XME | S&P Metals & Mining Select Industry Index | Metals and mining slice that can include coal |
| Materials | Materials | WOOD | S&P Global Timber & Forestry Index | Global timber and forestry proxy |
| Materials | Materials | GDX | [MarketVector Global Gold Miners Index](https://www.vaneck.com/us/en/investments/gold-miners-etf-gdx/portfolio/) | Global gold miner proxy |
| Real Estate | Equity Real Estate Investment Trusts (REITs) | RWR | [Dow Jones U.S. Select REIT Capped Index](https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-dow-jones-reit-etf-rwr) | U.S. equity REIT proxy |
| Real Estate | Equity Real Estate Investment Trusts (REITs) | REZ | [FTSE Nareit All Residential Capped Index](https://www.ishares.com/us/literature/fact-sheet/rez-ishares-residential-and-multisector-real-estate-etf-fund-fact-sheet-en-us.pdf) | Residential, health care, and self-storage mix |
| Real Estate | Real Estate Management & Development | — | [MSCI World Real Estate Management and Development Index](https://www.msci.com/documents/10199/69a81b10-86c4-489e-a1ca-b464ca97f49e) | GICS branch across developed markets. Use U.S. constituents for a U.S.-only basket. |
| Utilities | Utilities | PHO | [Nasdaq OMX US Water Index](https://www.invesco.com/us/en/financial-products/etfs/invesco-water-resources-etf.html) | Water theme spanning equipment and utilities. Use constituent baskets for individual electric, gas, water, multi-utility, or power producer branches. |

Use a custom basket when the selected branch needs a different geographic universe, has a material coverage gap, or must exclude the investment being hedged. To define an exact complement such as **Technology excluding Semiconductors**, remove the semiconductor constituents from the same parent index and rescale the remaining weights. The S&P Select Industry indices generally use the broader S&P Total Market Index universe, so check constituent and weight overlap before pairing a subsector ETF with an S&P 500 sector ETF. [S&P Select Industry methodology](https://www.spglobal.com/spdji/en/documents/methodologies/methodology-sp-select-industry-indices.pdf)

## Investment-specific analysis

1. **After choosing the investment and exposure targets**, estimate its starting sensitivities. Shortlist the selected exposures that are large enough to matter and estimated reliably enough to size a hedge. Size those knobs jointly and show their estimated effects on the exposures marked keep.
2. **Before applying the proposed hedge**, run a walk-forward backtest. At each step, size the hedge using only data available at the time and evaluate it over the next held-out period. Compare with the unhedged holding on exposure reduction, retention of the intended bet, unexplained risk, and costs.

The COP pilot already backtests [SPY](../specs/iteration_2/cop_spy_comparison.md), [IEF and UUP](../specs/iteration_3/cop_rate_dollar_comparison.md), and [the three together](../specs/iteration_4/cop_combined_hedge.md).

## Oil investment examples

| Case | Exposure to keep | Holding and knobs to use |
| --- | --- | --- |
| A. Oil-sector index for a sector bet | Oil-sector risk and growth | Keep the index. Use the **Equity market**, **Interest rates**, and **Currency** knobs where needed, while checking that the sector sensitivity is preserved. |
| B. Oil-company stock for a sector bet | Oil-sector risk and growth | Switch to a diversified oil-sector index, then use the same knobs as in A. If the stock must stay in the portfolio, add other producers to dilute company-specific risk. |
| C. Oil-company stock for a company-specific bet | Company-specific risk and return | Keep the stock. Use the **Industry** knob by shorting an oil-sector basket that excludes the company. Size it alongside the **Commodities** knob for crude oil and other core knobs as needed to reduce remaining shared exposures. |

In case C, the remaining return can still include risks outside the model.
