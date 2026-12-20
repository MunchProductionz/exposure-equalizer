# exposure-equalizer

Maximize desired exposure per unit of unwanted risk.

## Setup

Install `uv` and run these commands from the repository root. The project
requires Python 3.11 or newer.

```sh
uv sync --locked
uv run --locked pytest
```

## Configuration

Edit defaults in `configs/base.yaml`. To define an experiment, add a YAML file
under `configs/experiment/` containing only the values it changes. Select the
experiment by its filename without the `.yaml` extension.

```sh
uv run --locked python scripts/show_config.py
uv run --locked python scripts/show_config.py --experiment alternate-seed
```

The example experiment changes the seed to 7 and inherits the run name from the
base configuration. See [design decisions](docs/design.md) for merge behavior.

## Retrieve the case-study data

Run the retrieval command from the repository root.

```sh
uv run --locked python -m scripts.retrieve_data
```

The command downloads daily series over the configured dates into
`data/raw/fred/` and `data/raw/yahoo/`. Use `--experiment NAME` to select
a YAML override. Git ignores the default download directory.
See the [concept](docs/concept/exposure-equalizer.md) and
[iteration 1 spec](docs/specs/iteration_1/retrieval.md) for the case study and
source choices.

## Compare the COP hedges

With the case-study data downloaded, run the comparison project from the
repository root.

```sh
uv run --locked --package cop-spy-comparison python -m scripts.compare_cop
```

The report compares no, half, and full SPY hedges on COP and reports the EOG/FANG
peer spread separately. The default destination is
`outputs/iteration_2/cop_spy_comparison.md`. Use `--experiment NAME` for a
comparison override. The [iteration 2 spec](docs/specs/iteration_2/cop_spy_comparison.md)
describes the walk-forward fit and cost assumptions.

Run the separate IEF yield and UUP dollar comparisons on the same local data.

```sh
uv run --locked --package cop-spy-comparison python -m scripts.compare_cop --rate-dollar
```

The default rate and dollar report is `outputs/iteration_3/cop_rate_dollar_comparison.md`.
See the [iteration 3 spec](docs/specs/iteration_3/cop_rate_dollar_comparison.md)
for the two hedge targets and how retention is calculated.

Compare the combined SPY, IEF, and UUP hedge with the individual hedges on the
same held-out weeks.

```sh
uv run --locked --package cop-spy-comparison python -m scripts.compare_cop --combined
```

The default combined report is `outputs/iteration_4/cop_combined_hedge.md`.
See the [iteration 4 spec](docs/specs/iteration_4/cop_combined_hedge.md) for the
joint sizing rule and unwanted risk calculation.

Fit oil-constrained market, yield, and dollar baskets and compare them with the
existing COP hedges on the same held-out weeks.

```sh
uv run --locked --package cop-spy-comparison python -m scripts.compare_cop --pure-factor
```

The default report is `outputs/iteration_5/cop_pure_factor_comparison.md`.
See the [iteration 5 spec](docs/specs/iteration_5/cop_pure_factor_knobs.md) for
the calibration targets and evaluation.

Compare the credit, inflation compensation, and equity volatility knobs with
their simpler starting trades and the Iteration 5 COP hedge.

```sh
uv run --locked --package cop-spy-comparison python -m scripts.compare_cop --macro-factors
```

The default report is `outputs/iteration_6/cop_macro_factor_comparison.md`.
See the [iteration 6 spec](docs/specs/iteration_6/cop_macro_factor_knobs.md) for
the Baa credit benchmark, seven-driver fit, and backtest results.

Generate the standalone [COP exposure visualization](docs/specs/iteration_7/cop_exposure_visualization.md)
to compare the gross caps on the same held-out weeks.

```sh
uv run --locked --package cop-spy-comparison python -m scripts.compare_cop --macro-html
```

Open `outputs/iteration_7/cop_exposures.html` in a browser.

Run the retrieval and comparison tests together with the whole workspace installed.

```sh
uv run --locked --all-packages pytest tests src/cop_spy_comparison/tests
```
