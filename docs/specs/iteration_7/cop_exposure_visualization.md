# Iteration 7 — COP exposure visualization

Generate a standalone HTML report from the [COP macro-factor backtest](../iteration_6/cop_macro_factor_knobs.md). Compare unhedged COP with the all-six hedge for each configured gross cap and for the uncapped policy.

- Use the same eligible held-out weeks, realized exposures, and policy metrics as the Markdown report. For each driver, multiply the fitted coefficient by the sample standard deviation of its weekly moves across those weeks. Show that signed return impact on a shared zero-centered scale fixed across selections. Mark WTI crude oil as the exposure to keep.
- Start with the largest configured cap. The selector switches the chart and updates unwanted risk removed, oil sensitivity retained, and peak gross hedge. Display each driver's typical move in its original units.
- Embed the data so the report runs as a local file. Keep investment selection, editable risk targets, and on-demand backtesting for a later iteration.

```sh
uv run --locked --package cop-spy-comparison python -m scripts.compare_cop --macro-html
```

The default output is `outputs/iteration_7/cop_exposures.html`. Caps and the output path come from `projects.cop_spy_comparison.macro_factors`.
