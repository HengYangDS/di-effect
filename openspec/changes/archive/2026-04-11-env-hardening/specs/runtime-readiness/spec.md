# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: Canonical Host Bootstrap Surfaces Share One Tracked Contract

The repository MUST drive contributor bootstrap, host-env diagnostics, and optional IDE alignment
from one tracked host environment contract instead of per-surface inline assumptions.

#### Scenario: host-env manager, bootstrap, and IDE sync reuse one contract

- GIVEN `.config/tooling/repo/host_env.toml` defines the canonical env name, Python minor,
  environment file, and manager candidates
- WHEN `di-effect env doctor`, `di-effect env apply`, or `di-effect workspace ide sync-sdk` resolves
  the contributor baseline
- THEN each surface MUST reuse that tracked contract
- AND each surface MUST report or apply the same env name and Python minor
- AND optional IDE alignment MUST target that same host env instead of a script-local default

#### Scenario: bootstrap help defaults to the host contract and fences historical recipes

- GIVEN an operator runs `di-effect env apply` without selecting a historical tool
- WHEN the bootstrap helper renders guidance
- THEN it MUST print the canonical host-env workflow first
- AND historical `pip`, `uv`, `conda`, or `poetry` recipes MUST remain available only through
  `--tool historical` or an explicit historical tool key
- AND those compatibility recipes MUST NOT become the documented default contributor path

### Requirement: Governed Host Dependency Installs Reuse One Installer Surface

Governed contributor bootstrap and proof entry surfaces MUST install the tracked dependency groups
through one shared installer command instead of duplicating inline lockfile-selection logic.

#### Scenario: tracked CI and local shortcuts reuse the shared installer

- GIVEN a tracked CI template, justfile shortcut, or host bootstrap surface needs the dev baseline
  dependencies
- WHEN it installs the repository dependency group
- THEN it MUST call `di-effect env install`
- AND lock-required surfaces MUST pass `--require-lock`
- AND optional groups MUST remain additive on top of the canonical host env instead of creating a
  second contributor baseline
