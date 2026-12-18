"""Load and validate project configuration from YAML files."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field


class RunConfig(BaseModel):
    """Settings that identify a run and control its random seed."""

    model_config = ConfigDict(extra="forbid", strict=True)

    name: str = Field(min_length=1)
    seed: int = Field(ge=0)


class ProjectConfig(BaseModel):
    """Validated configuration for an exposure-equalizer run."""

    model_config = ConfigDict(extra="forbid", strict=True)

    run: RunConfig


def load_config(base_path: Path, override_path: Path | None = None) -> ProjectConfig:
    """Load the base file, merge one optional override, and validate the result."""
    values = _read_mapping(base_path)
    if override_path is not None:
        values = _merge_mappings(values, _read_mapping(override_path))
    return ProjectConfig.model_validate(values)


def _read_mapping(path: Path) -> dict[str, object]:
    """Read a YAML file with a mapping at its root."""
    with path.open(encoding="utf-8") as config_file:
        values = yaml.safe_load(config_file)
    if not isinstance(values, dict):
        raise ValueError(f"{path} must contain a YAML mapping")
    return values


def _merge_mappings(
    base: dict[str, object], override: dict[str, object]
) -> dict[str, object]:
    """Recursively merge mappings and replace all other values."""
    merged = base.copy()
    for key, override_value in override.items():
        base_value = merged.get(key)
        if isinstance(base_value, dict) and isinstance(override_value, dict):
            merged[key] = _merge_mappings(base_value, override_value)
        else:
            merged[key] = override_value
    return merged
