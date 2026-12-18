"""Check configuration defaults, nested overrides, and validation."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from exposure_equalizer.config import load_config

CONFIG_DIR = Path(__file__).resolve().parents[1] / "configs"
BASE_PATH = CONFIG_DIR / "base.yaml"


def test_loads_base_defaults() -> None:
    """Read the baseline run settings from the tracked YAML file."""
    config = load_config(BASE_PATH)

    assert config.run.name == "baseline"
    assert config.run.seed == 42


def test_merges_named_override() -> None:
    """Replace the seed and preserve its sibling setting."""
    config = load_config(BASE_PATH, CONFIG_DIR / "experiment" / "alternate-seed.yaml")

    assert config.run.name == "baseline"
    assert config.run.seed == 7


@pytest.mark.parametrize("override_yaml", ['run:\n  seed: "7"\n', "run:\n  unknown: 1\n"])
def test_rejects_invalid_merged_settings(tmp_path: Path, override_yaml: str) -> None:
    """Reject the wrong seed type and unknown settings after merging."""
    override_path = tmp_path / "invalid.yaml"
    override_path.write_text(override_yaml, encoding="utf-8")

    with pytest.raises(ValidationError):
        load_config(BASE_PATH, override_path)
