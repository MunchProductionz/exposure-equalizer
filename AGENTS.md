# Project guidance

Set up the repository as a Python project with a `src/` layout. Use `uv` to manage dependencies and run Python commands. Declare project metadata and dependencies in `pyproject.toml` and commit `uv.lock`.

## Project structure

```text
pyproject.toml            Project metadata, dependencies, and tooling
uv.lock                   Locked dependency versions
README.md                 Setup and common commands
src/<package>/            Reusable code, grouped by responsibility
scripts/                  Thin entry points that call into the package
configs/base.yaml         Default settings
configs/experiment/       Named overrides for individual runs
tests/                    Automated tests
docs/                     Design decisions and deliberate simplifications
data/                     Input data, when needed
outputs/                  Generated results, when needed
```

## Coding principles

- Keep core logic in `src/<package>/` so scripts and tests can call it directly. Organize modules by responsibility as the project grows.
- Type function signatures and use descriptive names. Use plain typed arguments for simple values and dataclasses or other typed models for structured inputs and outputs.
- Give each module a top-level docstring and each function a one-line docstring. Omit inline and block comments. Prefer explicit loops over list and dict comprehensions, and use vectorized operations for array or tensor math where appropriate.
- Keep all configuration defaults in `configs/base.yaml`. Recursively merge one selected override from `configs/experiment/` onto the defaults, then validate the merged configuration with Pydantic. Each override should contain only the values it changes.
- Keep tests and examples small and reproducible. Seed randomness where used, verify changes with `uv run`, and record deliberate simplifications in `docs/`.
