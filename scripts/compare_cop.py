"""Compare quarterly SPY hedge policies for COP using local market data."""

import argparse
from pathlib import Path

from yaml import YAMLError

from cop_spy_comparison.comparison import run_comparison
from cop_spy_comparison.config import ComparisonConfig
from cop_spy_comparison.report import render_report
from exposure_equalizer.config import load_config


def main() -> None:
    """Load one experiment, run the comparison, and write its Markdown report."""
    repo_root = Path(__file__).resolve().parents[1]
    config_dir = repo_root / "configs"
    experiments: dict[str, Path] = {}
    for path in sorted((config_dir / "experiment").glob("*.yaml")):
        experiments[path.stem] = path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", choices=tuple(experiments))
    arguments = parser.parse_args()
    try:
        config = load_config(config_dir / "base.yaml", experiments.get(arguments.experiment))
        if "cop_spy_comparison" not in config.projects:
            raise ValueError("missing projects.cop_spy_comparison configuration")
        settings = ComparisonConfig.model_validate(config.projects["cop_spy_comparison"])
        result = run_comparison(repo_root / config.retrieval.output_dir, settings)
        destination = repo_root / settings.report_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(render_report(result, settings), encoding="utf-8")
    except (OSError, ValueError, YAMLError) as error:
        parser.error(str(error))
    print(destination)


if __name__ == "__main__":
    main()
