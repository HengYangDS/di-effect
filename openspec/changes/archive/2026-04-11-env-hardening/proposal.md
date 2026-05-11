# Proposal: Harden Canonical Host Env And Checkout-Aware Runtime

---

## Why

The `task/env-hardening` branch consolidates contributor bootstrap, dependency installation, and
local control-plane mutation around one canonical host environment and one checkout-aware shared
runtime root. Before this hardening slice, docs, CI templates, justfile shortcuts, IDE sync, and
task-claim flows each carried slightly different assumptions about which Python baseline, install
command, or checkout root should be authoritative.

The same branch also repairs CLI proof surfaces that drifted after governed scripts moved to shared
Typer/config wiring. Inventory, smoke, completion, and changed-only policy targeting still need to
resolve the real package-owned CLI app boundary instead of treating helper modules as standalone
commands.

---

## What Changes

In scope:

- Introduce a tracked host-env contract and stdlib-safe helpers for env name, Python minor,
  environment file, manager selection, and forbidden local env paths.
- Route local bootstrap, CI templates, docs, justfile entrypoints, and PyCharm SDK sync through
  shared host-env and dependency-install surfaces.
- Persist task executions through a checkout-aware shared agents runtime directory and keep
  bootstrap-enabled claims convergent when they re-run inside linked task worktrees.
- Keep CLI inventory, smoke, completion generation, and changed-only policy targeting aligned on
  package-owned Typer entrypoints and doctor command roots.

Out of scope:

- Supporting multiple long-lived contributor baselines or restoring `.venv`, `venv`,
  `var/venvs/dev`, or `var/venvs/poetry-dev` as canonical workflows.
- Changing remote publication rules for `task/*`, `integration/*`, or `submit/*`.
- A broad CLI/package topology redesign beyond the governed entrypoint-discovery and config-surface
  repairs needed for this branch.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: change=local contributor bootstrap MUST converge on one tracked host env
  contract, one shared dependency install surface, and one optional IDE sync path instead of
  per-worktree baseline recipes
- `control-plane-coordination`: change=task claims and execution records MUST bind mutable work to
  the active linked checkout and persist shared runtime state through one checkout-aware agents
  registry
- `proof-lane-execution`: change=CLI proof surfaces MUST resolve package-owned Typer entrypoints and
  doctor command roots without treating helper modules as standalone CLI apps

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/host_env.toml`
  - `pixi.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/contract.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/runtime/installation.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/control.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/commands/ops/bootstrap_agentic_team_workspace.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/sync/sdk.py`
  - `packages/di-effect-cli/src/di_effect_cli/control_plane/commands/lease`
  - `packages/di-effect-cli/src/di_effect_cli/control_plane/io/paths.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_execution_store.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane_runtime.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/cli/completions.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/smoke.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/completions.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/scope/change_flags.py`
  - targeted unit tests under `tests/unit/di_effect_cli/` and package-owned regression tests under
    `tests/unit/di_effect_tooling/`

- Interfaces, migrations, or operational risks:

  - contributors now bootstrap the canonical `di-effect` host env through `di-effect env apply`
  - tracked CI/dev shortcuts now call `di-effect env install` instead of duplicating inline
    `pip install -r` logic
  - control-plane execution state now lives under the shared agents runtime directory resolved from
    the active checkout context
  - CLI completion, smoke, and inventory repair logic now treats package helper modules as
    non-entrypoint implementation details
