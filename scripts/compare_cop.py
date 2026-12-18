"""Compare quarterly fund hedge policies for COP using local market data."""

import argparse
from pathlib import Path

from yaml import YAMLError

from cop_spy_comparison.comparison import run_comparison, run_rate_dollar_comparison
from cop_spy_comparison.config import ComparisonConfig
from cop_spy_comparison.report import render_rate_dollar_report, render_report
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
    parser.add_argument(
        "--rate-dollar", action="store_true", help="Compare the rate and dollar hedges"
    )
    arguments = parser.parse_args()
    try:
        config = load_config(config_dir / "base.yaml", experiments.get(arguments.experiment))
        if "cop_spy_comparison" not in config.projects:
            raise ValueError("missing projects.cop_spy_comparison configuration")
        settings = ComparisonConfig.model_validate(config.projects["cop_spy_comparison"])
        input_dir = repo_root / config.retrieval.output_dir
        if arguments.rate_dollar:
            rate_dollar = settings.rate_dollar
            if rate_dollar is None:
                raise ValueError("missing rate_dollar configuration")
            yield_result, dollar_result = run_rate_dollar_comparison(
                input_dir, settings, rate_dollar
            )
            destination = repo_root / rate_dollar.report_path
            report = render_rate_dollar_report(yield_result, dollar_result, settings, rate_dollar)
        else:
            result = run_comparison(input_dir, settings)
            destination = repo_root / settings.report_path
            report = render_report(result, settings)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(report, encoding="utf-8")
    except (OSError, ValueError, YAMLError) as error:
        parser.error(str(error))
    print(destination)


if __name__ == "__main__":
    main()
