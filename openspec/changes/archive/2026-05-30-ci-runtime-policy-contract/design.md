# Design: CI Runtime Policy Contract

## Owner Surfaces

The check is a projection validator, not a new authority. It reads existing SSOTs:

- Python default/min/max: `pyproject.toml` `tool.di_effect.python`
- CI role layout: `.config/tooling/repo/config_layout.toml`
- Optional Pydantic posture: `.config/tooling/repo/optional_dependencies.toml`
- CLI framework replacement boundary: `.config/tooling/repo/cli_framework.toml`
- CI projections: `.config/ci/templates/hosted/*`, `.github/workflows/ci.yml`, `.gitlab-ci.yml`, and
  `.config/ci/emulators/*`

## Runtime Rule

The repository supports Python `3.12` through `3.14` as the validated portability window. `3.12`
remains the root default and the runtime floor. Hosted and emulated jobs that are not explicit
portability matrix jobs must resolve `python` and `DI_EFFECT_PYTHON` to that root default. Only
explicit portability lanes may use `3.13` or `3.14`.

## Check Shape

The new command collects issues from CI policy facts and YAML projections:

- required `tool.di_effect.python` values exist and the default is inside the declared range
- `.config/ci` root policy still allows only `README.md` plus declared role directories
- required CI helper/template/emulator/policy files are still declared by config-layout policy
- Pydantic policy keeps an explicit owner, optional extra, Pydantic 2 runtime family,
  `model_validate`, and promotion requirements
- CLI framework policy keeps Typer active and Cyclopts benchmark-gated until migration evidence
  exists
- hosted GitLab non-portability jobs inherit the root default Python image
- hosted GitHub non-matrix setup-python steps use the root default Python
- GitLab/GitHub/local emulator bootstrap surfaces call `check_python_runtime.sh`
- GitLab and local emulator portability matrix jobs opt into `DI_EFFECT_CI_PYTHON_MATRIX=1`

## Tradeoff

This adds a check rather than a new policy file because the necessary owners already exist. Creating
a `ci_runtime_policy.toml` would duplicate facts and weaken SSOT. The check composes the owners and
fails when their projections drift.
