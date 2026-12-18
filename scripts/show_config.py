"""Print the validated settings for a base or named experiment run."""

import argparse
from pathlib import Path

from yaml import YAMLError

from exposure_equalizer.config import load_config


def main() -> None:
    """Print the effective configuration as formatted JSON."""
    config_dir = Path(__file__).resolve().parents[1] / "configs"
    experiments: dict[str, Path] = {}
    for path in sorted((config_dir / "experiment").glob("*.yaml")):
        experiments[path.stem] = path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", choices=tuple(experiments))
    arguments = parser.parse_args()

    try:
        config = load_config(
            config_dir / "base.yaml", experiments.get(arguments.experiment)
        )
    except (OSError, ValueError, YAMLError) as error:
        parser.error(str(error))
    print(config.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
