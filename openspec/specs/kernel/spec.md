# kernel Specification

---

## Purpose

Establish a package-first core where the `di-effect-core` and `di-effect-tooling` packages
provide the authoritative bootstrap and execution environment, replacing legacy top-level scripts.

---

## Requirements

### Requirement: Governance Package Core

The core runtime MUST enforce mandatory IR emission and audit envelope wrapping for all subject-transition events.

#### Scenario: Mandatory Audit Wrap

- Given a core runtime transition
- When the execution begins
- Then the transition MUST emit a signed Audit Envelope containing the transition's IR CAS hash.

### Requirement: Unified CLI Entry Point

The repository MUST implement `di-effect-cli` as the unified entry point.

#### Scenario:

When checking environment readiness, the developer must use `di-effect env doctor`.

### Requirement: Universal Gate Hardening

The Universal Gate MUST be elevated to strict-blocking mode.

#### Scenario:

When a commit is made that violates architecture contracts, the pre-commit hook must block the operation.

### Requirement: Legacy Script Decommissioning

Legacy top-level script logic in `scripts/env/` MUST be decommissioned.

#### Scenario:

Direct execution of legacy environment management scripts must be replaced by CLI commands.

### Requirement: Kernel CLI Runtime Defers Framework Imports Outside CLI Paths

The repository kernel MUST defer `click` and `typer` imports until CLI-only code paths actually use
those frameworks. Non-CLI runtime helpers exported from `di_effect_tooling.cli.runtime` MUST remain
importable without eagerly loading parser frameworks.

#### Scenario: non-CLI helper import avoids eager framework loading

- GIVEN a repo-local validation or metadata helper imports `CLIError` or other non-CLI helpers from
  `di_effect_tooling.cli.runtime`
- WHEN that helper module is imported in a minimal environment
- THEN `click` and `typer` MUST not be imported eagerly
- AND the non-CLI helper import MUST remain available without CLI framework side effects

#### Scenario: CLI entrypoints still resolve framework APIs on first use

- GIVEN a CLI script imports `click` or `typer` from `di_effect_tooling.cli.runtime`
- WHEN the script constructs CLI commands or handles click-specific runtime exceptions
- THEN the runtime surface MUST resolve the real framework modules on first use
- AND existing CLI behavior MUST stay intact

### Requirement: Host Env Contract And Manager Are Self-Hosting

The repository kernel MUST keep the canonical host-env contract loader and manager runnable from a
bare interpreter using only the Python standard library and bootstrap-safe package owners in the
checked-out repository tree.

#### Scenario: bare interpreter can doctor the tracked host env without CLI runtime imports

- GIVEN `di_effect_tooling.cli`, `click`, `typer`, `di_effect_stdlib`, and `lazy_object_proxy`
  imports are unavailable in the active interpreter
- WHEN an operator runs `python -m scripts.env.manage_host_env doctor --repo-root <repo-root>`
- THEN the command MUST still load the tracked host-env contract and emit a deterministic status
  report
- AND the command MUST fail only on real contract/manager state, not because the shared CLI runtime
  was imported first

#### Scenario: script shell delegates to the canonical package owner

- GIVEN `di_effect_tooling.repo.env_management` is the canonical host-env behavior owner
- WHEN an operator runs `python -m scripts.env.manage_host_env apply`, `doctor`, or `python`
- THEN the script entrypoint MUST delegate host-env behavior to the package owner instead of
  reimplementing the logic locally
- AND host-env status formatting MUST come from the same canonical owner

#### Scenario: lightweight interpreter ensure does not replay full dependency sync

- GIVEN an operator runs `python -m scripts.env.manage_host_env python --ensure`
- WHEN the canonical host env already exists or only the interpreter minor version needs repair
- THEN the command MUST ensure interpreter availability and print the canonical Python path
- AND it MUST NOT replay locked requirements installation on every call
- AND full dependency convergence MUST remain explicit through `env apply`

#### Scenario: doctor validates explicit lock-sync proof instead of env-file preload

- GIVEN `environment.yml` is only the substrate env baseline
- AND locked requirements sync has not been proven for the current lock/interpreter pair
- WHEN an operator runs `python -m scripts.env.manage_host_env doctor`
- THEN the command MUST fail host-env readiness
- AND it MUST point at `env apply` as the repair surface
- AND it MUST report the shared proof artifact path used for cross-worktree readiness validation

#### Scenario: public setup surfaces no longer advertise repo-local dev env bootstrap flows

- GIVEN the tracked host env is the canonical local development baseline
- WHEN an operator follows the public onboarding, runbook, README, or justfile environment entry
  surfaces
- THEN those surfaces MUST point to `manage_host_env` and lock-first requirements installation
- AND they MUST NOT present repo-local `uv` / `pip + venv` / Poetry development setup as the
  primary path

### Requirement: Install Requirements Entrypoint Is Self-Hosting

The repository kernel MUST keep `scripts.env.install_requirements` runnable from a bare interpreter
without importing the shared CLI runtime layer first.

#### Scenario: clean interpreter resolves the canonical requirements path

- GIVEN `di_effect_tooling.cli`, `click`, and `typer` imports are unavailable in the active
  interpreter
- WHEN an operator runs `python -m scripts.env.install_requirements --group dev --print-path`
- THEN the command MUST resolve the canonical requirements file path and exit successfully
- AND the script MUST keep delegating requirements resolution to the canonical package-owned
  requirements-management logic

#### Scenario: install command preserves lock-first behavior

- GIVEN an operator runs `python -m scripts.env.install_requirements --group dev --require-lock`
- WHEN the matching lockfile exists
- THEN the command MUST install from the lockfile instead of silently floating to a `.txt`
  requirements manifest

### Requirement: Kernel Policy Concepts Keep One Canonical Naming Surface

The repository kernel MUST not keep transitional policy alias modules or alias check entrypoints
once the canonical policy surface exists and no tracked in-tree behavior depends on the alias.

#### Scenario: canonical policy modules replace alias naming shells

- GIVEN a repo policy concept already has a canonical module and canonical constants
- WHEN maintainers audit transitional compatibility aliases in the kernel
- THEN alias-only naming-view modules MUST be removed
- AND tracked tests and lint baselines MUST stop referencing the removed aliases

#### Scenario: canonical check entrypoint replaces alias wrapper

- GIVEN a repo policy check already has a canonical script entrypoint
- WHEN maintainers audit transitional check wrappers
- THEN alias wrapper entrypoints MUST be removed
- AND operators MUST use the canonical check command path only

### Requirement: Governance Kernel Truth Source Consolidation

The repository MUST maintain exactly one canonical pivot-native routing and waiver registry in `system/pivots.toml`. Legacy subject-native (`profile.toml`) or standalone exception (`exceptions.toml`) registries MUST be decommissioned.

#### Scenario: kernel bootstrap resolves waivers from the pivot registry

- GIVEN a governance pivot has declared `waiver` entries in `system/pivots.toml`
- AND the legacy `system/exceptions.toml` file has been moved to archive
- WHEN the governance kernel bootstrap logic loads exceptions via `load_governance_kernel_exceptions()`
- THEN the returned payload MUST include the dynamic projection of those waivers
- AND it MUST remain compatible with existing exception-policy consumers

### Requirement: Stale Agent Detection

The control plane MUST identify and warn about agents whose heartbeats are older than 120 seconds.

#### Scenario: Stale Warning on Board

- Given a stale pulse file (>120s old)
- When the board is synchronized
- Then the agent status MUST be displayed as 'stale' with its age.
