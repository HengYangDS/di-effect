# Proposal: Harden Canonical Host Env And Checkout-Aware Runtime

______________________________________________________________________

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

______________________________________________________________________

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

______________________________________________________________________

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
- `proof-lane-execution`: change=CLI proof surfaces MUST resolve package-owned Typer entrypoints
  and doctor command roots without treating helper modules as standalone CLI apps

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/host_env.toml`
  - `.config/tooling/conda/environment.yml`
  - `scripts/env/bootstrap_env.py`
  - `scripts/env/host_env_contract.py`
  - `scripts/env/install_requirements.py`
  - `scripts/env/manage_host_env.py`
  - `scripts/ops/bootstrap_local_workspace.py`
  - `scripts/sync/sync_pycharm_sdk.py`
  - `packages/di-effect-cli/src/di_effect_cli/agents/commands/claims.py`
  - `packages/di-effect-cli/src/di_effect_cli/agents/io/paths.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_execution_store.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane_runtime.py`
  - `scripts/generate/generate_completions.py`
  - `scripts/checks/check_cli_smoke.py`
  - `scripts/checks/check_cli_completions.py`
  - `scripts/run/policy/change_flags.py`
  - targeted unit tests under `tests/unit/di_effect_cli/`, `tests/unit/di_effect_tooling/`, and
    `tests/unit/scripts/`

- Interfaces, migrations, or operational risks:

  - contributors now bootstrap the canonical `di-effect` host env through
    `python -m scripts.ops.bootstrap_local_workspace apply`
  - tracked CI/dev shortcuts now call `python -m scripts.env.install_requirements` instead of
    duplicating inline `pip install -r` logic
  - control-plane execution state now lives under the shared agents runtime directory resolved from
    the active checkout context
  - CLI completion, smoke, and inventory repair logic now treats package helper modules as
    non-entrypoint implementation details
