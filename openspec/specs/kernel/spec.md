# kernel Specification

---

## Purpose

Establish a package-first core where the `di-effect-core` and `di-effect-tooling` packages provide
the authoritative bootstrap and execution environment, while the bare-repo bootstrap plane stays
thin and bootstrap-safe.

---

## Requirements

### Requirement: Governance Package Core

The core runtime MUST enforce mandatory IR emission and audit envelope wrapping for all
subject-transition events.

#### Scenario: Mandatory Audit Wrap

- Given a core runtime transition
- When the execution begins
- Then the transition MUST emit a signed Audit Envelope containing the transition's IR CAS hash.

### Requirement: Unified CLI Entry Point

The repository MUST implement `di-effect-cli` as the unified entry point.

#### Scenario:

When checking environment readiness, the developer must use
`di-effect env doctor --repo-root <repo-root>`.

### Requirement: Universal Gate Hardening

The Universal Gate MUST be elevated to strict-blocking mode.

#### Scenario:

When a commit is made that violates architecture contracts, the pre-commit hook must block the
operation.

### Requirement: Public Env Plane Stays Thin

The `di-effect env ...` public env plane MUST stay thin over canonical package owners.

#### Scenario:

When environment bootstrap is required from a bare repo root, the public env plane must delegate to
package-owned control or management modules instead of owning standalone logic.

### Requirement: Kernel CLI Runtime Defers Framework Imports Outside CLI Paths

The repository kernel MUST defer `click` and `typer` imports until CLI-only code paths actually use
those frameworks. Non-CLI runtime helpers exported from
`di_effect_tooling.cli.runtime_support.runtime` MUST remain importable without eagerly loading
parser frameworks.

#### Scenario: non-CLI helper import avoids eager framework loading

- GIVEN a repo-local validation or metadata helper imports `CLIError` or other non-CLI helpers from
  `di_effect_tooling.cli.runtime_support.runtime`
- WHEN that helper module is imported in a minimal environment
- THEN `click` and `typer` MUST not be imported eagerly
- AND the non-CLI helper import MUST remain available without CLI framework side effects

#### Scenario: CLI entrypoints still resolve framework APIs on first use

- GIVEN a CLI script imports `click` or `typer` from `di_effect_tooling.cli.runtime_support.runtime`
- WHEN the script constructs CLI commands or handles click-specific runtime exceptions
- THEN the runtime surface MUST resolve the real framework modules on first use
- AND existing CLI behavior MUST stay intact

### Requirement: Host Env Contract And Manager Are Self-Hosting

The repository kernel MUST keep the canonical host-env contract loader and manager runnable from a
bare interpreter using only the Python standard library and bootstrap-safe package owners in the
checked-out repository tree.

#### Scenario: bare interpreter can doctor the tracked host env without bootstrap drift

- GIVEN `di_effect_tooling.cli`, `click`, `typer`, `di_effect_stdlib`, and `lazy_object_proxy`
  imports are unavailable in the active interpreter
- WHEN an operator runs `di-effect env doctor --repo-root <repo-root>`
- THEN the command MUST still load the tracked host-env contract and emit a deterministic status
  report
- AND the command MUST fail only on real contract/manager state, not because the shared CLI runtime
  was imported first

#### Scenario: bootstrap shell delegates to the canonical package owner

- GIVEN `di_effect_tooling.repo.host_env.management` is the canonical host-env behavior owner
- WHEN an operator runs `di-effect env apply`, `doctor`, or `python`
- THEN the bootstrap shell MUST delegate host-env behavior to the package owner instead of
  reimplementing the logic locally
- AND host-env status formatting MUST come from the same canonical owner

#### Scenario: lightweight interpreter ensure does not replay full dependency sync

- GIVEN an operator runs `di-effect env python --ensure`
- WHEN the canonical host env already exists or only the interpreter minor version needs repair
- THEN the command MUST ensure interpreter availability and print the canonical Python path
- AND it MUST NOT replay locked requirements installation on every call
- AND full dependency convergence MUST remain explicit through `di-effect env apply`

#### Scenario: doctor validates explicit lock-sync proof instead of manifest preload

- GIVEN `pixi.toml` plus `pixi.lock` define the canonical host-env substrate
- AND locked requirements sync has not been proven for the current lock/interpreter pair
- WHEN an operator runs `di-effect env doctor`
- THEN the command MUST fail host-env readiness
- AND it MUST point at `env apply` as the repair surface
- AND it MUST report the shared proof artifact path used for cross-worktree readiness validation

#### Scenario: public setup surfaces no longer advertise repo-local dev env bootstrap flows

- GIVEN the tracked host env is the canonical local development baseline
- WHEN an operator follows the public onboarding, runbook, README, or justfile environment entry
  surfaces
- THEN those surfaces MUST point to `di-effect env` and `di-effect env install`
- AND they MUST NOT present repo-local `uv` / `pip + venv` / Poetry development setup as the primary
  path

### Requirement: Install Requirements Entrypoint Is Self-Hosting

The repository kernel MUST keep `di-effect env install` runnable from a bare interpreter without
bootstrap drift or premature CLI-runtime imports.

#### Scenario: clean interpreter resolves the canonical requirements path

- GIVEN `di_effect_tooling.cli`, `click`, and `typer` imports are unavailable in the active
  interpreter
- WHEN an operator runs `di-effect env install --group dev --print-path`
- THEN the command MUST resolve the canonical requirements file path and exit successfully
- AND the bootstrap shell MUST keep delegating requirements resolution to the canonical
  package-owned requirements-management logic

#### Scenario: install command preserves lock-first behavior

- GIVEN an operator runs `di-effect env install --group dev --require-lock`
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

### Requirement: Subject Routing Truth Source Consolidation

The repository MUST maintain exactly one canonical subject-routing and waiver registry in
`system/routing.toml`. Historical planning (`profile.toml`) or standalone exception
(`exceptions.toml`) registries MUST be decommissioned.

#### Scenario: subject-routing readers resolve waivers from the canonical registry

- GIVEN a governed subject has declared `waiver` entries in `system/routing.toml`
- AND the retired `system/exceptions.toml` file has been moved to archive
- WHEN canonical subject-routing or exception-policy readers load waiver data
- THEN the returned payload MUST include the dynamic projection of those waivers
- AND it MUST remain consumable by exception-policy readers without parallel truth sources
- AND maintainers MUST NOT restore standalone governance-kernel bootstrap helpers or exception
  registries as parallel truth sources

### Requirement: Stale Agent Detection

The control plane MUST identify and warn about agents whose heartbeats are older than 120 seconds.

#### Scenario: Stale Warning on Board

- Given a stale pulse file (>120s old)
- When the board is synchronized
- Then the agent status MUST be displayed as 'stale' with its age.

### Requirement: Durable Transition Execution Has One Canonical Runtime Owner

The repository kernel MUST separate durable transition execution shells from external orchestrator
adapter surfaces and MUST keep exactly one canonical repo-runtime durable executor at a time.

#### Scenario: Temporal remains the repo-kernel durable executor

- GIVEN repo-owned unattended execution runs through the governed local runtime stack
- WHEN maintainers classify the workflow technologies involved
- THEN Temporal MUST be treated as the durable transition executor for repo-system transitions
- AND Airflow, Dagster, Prefect, and DolphinScheduler MUST NOT become co-equal kernel runtime owners
  solely because the repository can export capability workflows to them

#### Scenario: future Argo adoption is judged as a worker-shell replacement question

- GIVEN maintainers evaluate Argo Workflows for future durable execution
- WHEN they compare it with the current Temporal runtime
- THEN Argo MUST be treated as a candidate worker or execution shell for the same durable-transition
  subject
- AND the repository MUST NOT introduce Argo beside Temporal as a second co-equal durable executor
  for the same kernel runtime

### Requirement: Kernel-Governed Surfaces Converge On Canonical Owners

The repository kernel MUST keep governed package, script, and test surfaces on concrete
package-owned owners instead of forwarding residue, script-local default coupling, or
direct fixture writes that bypass canonical helpers.

#### Scenario: boundary-only package root does not re-export implementation

- GIVEN a package or subpackage root exists only to mark a governed kernel boundary
- WHEN maintainers audit its `__init__.py`
- THEN the file MUST stay boundary-only
- AND it MUST NOT import or re-export sibling implementation symbols as active
  repository truth

#### Scenario: governed automation scripts share defaults through package owners

- GIVEN a governed automation script needs profile-backed defaults or a report-path
  contract that another workflow also consumes
- WHEN the script resolves those defaults
- THEN it MUST load tracked action-profile data from the script surface required by
  policy
- AND any reusable compatibility or cross-workflow default logic MUST live in a
  package-owned helper instead of a sibling script import
- AND canonical artifact families MUST continue to resolve through the shared artifact
  modules

#### Scenario: governed tests write TOML fixtures through canonical helpers

- GIVEN a governed test needs to materialize a TOML fixture that will be inspected by
  policy or runtime loaders
- WHEN the fixture is written to disk
- THEN the test MUST use the canonical TOML test helper surface
- AND direct TOML `Path.write_text(...)` fixture writes MUST be treated as kernel
  residue
