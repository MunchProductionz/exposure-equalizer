"""Download the daily inputs for the exposure equalizer case study."""

import argparse
from pathlib import Path

from yaml import YAMLError

from exposure_equalizer.config import load_config
from retrieval.download import retrieve_data


def main() -> None:
    """Load one experiment and store its market data in the configured folder."""
    repo_root = Path(__file__).resolve().parents[1]
    config_dir = repo_root / "configs"
    experiments: dict[str, Path] = {}
    for path in sorted((config_dir / "experiment").glob("*.yaml")):
        experiments[path.stem] = path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--experiment", choices=tuple(experiments), help="Named configuration override"
    )
    arguments = parser.parse_args()

    try:
        config = load_config(
            config_dir / "base.yaml", experiments.get(arguments.experiment)
        )
        output_dir = repo_root / config.retrieval.output_dir
        count = retrieve_data(config.retrieval, output_dir)
    except (OSError, ValueError, YAMLError) as error:
        parser.error(str(error))
    print(f"Wrote {count} series to {output_dir}")


if __name__ == "__main__":
    main()
