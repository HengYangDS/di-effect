# Delta for runtime-readiness

______________________________________________________________________

## ADDED Requirements

### Requirement: Canonical Host Bootstrap Surfaces Share One Tracked Contract

The repository MUST drive contributor bootstrap, host-env diagnostics, and optional IDE alignment
from one tracked host environment contract instead of per-surface inline assumptions.

#### Scenario: host-env manager, bootstrap, and IDE sync reuse one contract

- GIVEN `.config/tooling/repo/host_env.toml` defines the canonical env name, Python minor,
  environment file, and manager candidates
- WHEN `python -m scripts.env.manage_host_env`,
  `python -m scripts.ops.bootstrap_local_workspace`, or
  `python -m scripts.sync.sync_pycharm_sdk` resolves the contributor baseline
- THEN each surface MUST reuse that tracked contract
- AND each surface MUST report or apply the same env name and Python minor
- AND optional IDE alignment MUST target that same host env instead of a script-local default

#### Scenario: bootstrap help defaults to the host contract and fences legacy recipes

- GIVEN an operator runs `python -m scripts.env.bootstrap_env` without selecting a legacy tool
- WHEN the bootstrap helper renders guidance
- THEN it MUST print the canonical host-env workflow first
- AND legacy `pip`, `uv`, `conda`, or `poetry` recipes MUST remain available only through
  `--tool legacy` or an explicit legacy tool key
- AND those compatibility recipes MUST NOT become the documented default contributor path

### Requirement: Governed Host Dependency Installs Reuse One Installer Surface

Governed contributor bootstrap and proof entry surfaces MUST install the tracked dependency groups
through one shared installer command instead of duplicating inline lockfile-selection logic.

#### Scenario: tracked CI and local shortcuts reuse the shared installer

- GIVEN a tracked CI template, justfile shortcut, or host bootstrap surface needs the dev baseline
  dependencies
- WHEN it installs the repository dependency group
- THEN it MUST call `python -m scripts.env.install_requirements`
- AND lock-required surfaces MUST pass `--require-lock`
- AND optional groups MUST remain additive on top of the canonical host env instead of creating a
  second contributor baseline
