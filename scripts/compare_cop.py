"""Compare quarterly fund hedge policies for COP using local market data."""

import argparse
from pathlib import Path

from yaml import YAMLError

from cop_spy_comparison.combined import run_combined_comparison
from cop_spy_comparison.comparison import run_comparison, run_rate_dollar_comparison
from cop_spy_comparison.config import ComparisonConfig
from cop_spy_comparison.html_report import render_macro_html
from cop_spy_comparison.macro import run_macro_comparison
from cop_spy_comparison.macro_report import render_macro_report
from cop_spy_comparison.report import (
    render_combined_report,
    render_pure_factor_report,
    render_rate_dollar_report,
    render_report,
)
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
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--rate-dollar", action="store_true", help="Compare the rate and dollar hedges"
    )
    modes.add_argument("--combined", action="store_true", help="Compare combined hedge policies")
    modes.add_argument("--pure-factor", action="store_true", help="Compare oil-constrained factor knobs")
    modes.add_argument("--macro-factors", action="store_true", help="Compare three macro factor knobs")
    modes.add_argument("--macro-html", action="store_true", help="Build the interactive COP exposure report")
    arguments = parser.parse_args()
    try:
        config = load_config(config_dir / "base.yaml", experiments.get(arguments.experiment))
        if "cop_spy_comparison" not in config.projects:
            raise ValueError("missing projects.cop_spy_comparison configuration")
        settings = ComparisonConfig.model_validate(config.projects["cop_spy_comparison"])
        input_dir = repo_root / config.retrieval.output_dir
        if arguments.macro_factors or arguments.macro_html:
            macro_settings = settings.macro_factors
            if macro_settings is None:
                raise ValueError("missing macro_factors configuration")
            macro_result = run_macro_comparison(input_dir, settings)
            if arguments.macro_html:
                if macro_settings.html_report_path is None:
                    raise ValueError("missing macro_factors.html_report_path configuration")
                destination = repo_root / macro_settings.html_report_path
                report = render_macro_html(macro_result, settings.cop_symbol)
            else:
                destination = repo_root / macro_settings.report_path
                report = render_macro_report(macro_result, settings, macro_settings)
        elif arguments.pure_factor:
            if settings.combined is None or settings.pure_factor is None:
                raise ValueError("missing combined or pure_factor configuration")
            pure_factor = settings.pure_factor
            result = run_combined_comparison(
                input_dir, settings, settings.combined, oil_symbol=pure_factor.oil_symbol
            )
            destination = repo_root / pure_factor.report_path
            report = render_pure_factor_report(result, settings, settings.combined)
        elif arguments.combined:
            combined = settings.combined
            if combined is None:
                raise ValueError("missing combined configuration")
            combined_result = run_combined_comparison(input_dir, settings, combined)
            destination = repo_root / combined.report_path
            report = render_combined_report(combined_result, settings, combined)
        elif arguments.rate_dollar:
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
