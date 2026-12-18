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
