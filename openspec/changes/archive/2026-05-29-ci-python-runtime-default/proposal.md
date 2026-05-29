# Proposal: CI Python Runtime Default

## Why

Hosted GitLab docs evidence showed Debian apt installing `python3.13` while bootstrapping Node for
the docs job. The repository command-plane still starts from the Python 3.12 container image, but
the CI template did not prove that `python` and `DI_EFFECT_PYTHON` continued to resolve to the
default runtime after bootstrap. That leaves room for confusing trace interpretation and future
runtime drift.

## What Changes

- Add a CI runtime check that validates `python` and `DI_EFFECT_PYTHON`.
- Use the root Python default for non-matrix CI jobs.
- Use `PYTHON_VERSION` only for declared Python portability matrix jobs.
- Re-run the check after GitLab docs installs Node so apt-installed system Python packages cannot
  silently redefine the repository command-plane runtime.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=hosted-ci-python-runtime; reuse=extend; change=hosted and emulated CI
  must prove non-portability jobs run the root default Python and portability jobs run their matrix
  interpreter; facet:surface=cli,docs; facet:lifecycle=validation

## Non-Goals

- No change to the Python support window.
- No dependency upgrade.
- No replacement of Typer or pydantic optionality.
