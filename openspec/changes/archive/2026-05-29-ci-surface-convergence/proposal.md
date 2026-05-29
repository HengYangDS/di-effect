# Proposal: CI Surface Convergence

## Why

Hosted GitLab pipelines for `974e4c2fd` showed two dependency bootstrap failures after the Python
runtime assertions passed:

- `policy` used Python 3.12 and failed during
  `uv pip install --system -r .config/requirements/requirements-dev.lock` while downloading
  `markupsafe==3.0.3`.
- `python-portability [3.14]` used Python 3.14 and failed during the same shared dependency install
  path while downloading `grimp==3.14`.

The failures prove that retrying only the optional pydantic smoke venv is too narrow. The shared CI
dependency bootstrap path needs a single repo-owned retry owner, and `.config/ci` needs a physical
layout that distinguishes scripts, hosted templates, local emulator configs, and policy files.

## What Changes

- Move CI shell scripts under `.config/ci/scripts/`.
- Move hosted CI source templates under `.config/ci/templates/hosted/`.
- Move local CI emulator configs under `.config/ci/emulators/`.
- Move CI policy data under `.config/ci/policies/`.
- Add one Python dependency installer script with bounded retry for pip and uv installs.
- Update generated hosted CI projections, local emulator defaults, docs, tests, and runtime
  readiness specification to use the new paths.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=ci-bootstrap-runtime; reuse=extract; change=shared CI dependency
  bootstrap must use one retrying repo-owned installer and the `.config/ci` physical layout must
  separate scripts, hosted templates, emulator configs, and policy data; facet:surface=cli;
  facet:lifecycle=validation
- `proof-lane-execution`: subject=hosted-gitlab-arm64-bootstrap; reuse=extend; change=hosted GitLab
  arm64 proof-lane template references move to the hosted template directory while preserving
  generated pipeline bootstrap parity; facet:surface=cli; facet:lifecycle=validation

## Non-Goals

- No change to the active Python runtime floor.
- No dependency version upgrade.
- No pydantic optionality change.
- No Typer-to-Cyclopts migration.
