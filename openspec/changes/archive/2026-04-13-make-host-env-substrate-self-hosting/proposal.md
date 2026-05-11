# Proposal: Make Host Env Substrate Self-Hosting

---

## Why

The repository already treats the tracked host environment as the canonical local baseline, but the
substrate under that contract has been split across contradictory layers:

- `di_effect_tooling.repo.host_env.contract` still pulled package helpers that were not safe in a
  bare interpreter.
- the bootstrap-safe host-env shell behind `di-effect env` reimplemented host-env logic instead of
  delegating to the package owner.
- `just env-help` still pointed at retired bootstrap tool aliases (`--tool host` / `historical`),
  which is a broken surface and a residue source.

That violates the repo's own direction: SSOT, DRY, and "if not necessary, do not add entities". The
host-env contract has to be one self-hosting kernel, and script/justfile surfaces should be thin
projections over it.

---

## What Changes

In scope:

- Make `di_effect_tooling.repo.host_env.contract` load the tracked host-env TOML with stdlib-only
  helpers.
- Treat `di_effect_tooling.repo.host_env.management` as the only canonical host-env owner, including
  status emission.
- Rewrite the bootstrap-safe host-env shell behind `di-effect env` into a stdlib CLI wrapper that
  delegates to the canonical package owner.
- Keep `python --ensure` as a lightweight interpreter-availability path: ensure the canonical env
  interpreter exists and matches the tracked Python minor version without replaying locked
  requirements installation on every call.
- Remove implicit `requirements-dev.txt` installation from `environment.yml` and replace it with a
  shared lock-sync proof keyed by the primary checkout so `doctor` can validate real convergence
  across linked worktrees.
- Retire compatibility-only `scripts.env.host_env_contract` so tests and internal callers import the
  package-owned contract helpers directly.
- Retire compatibility-only script-local host-env aliases once tracked callers no longer depend on
  them.
- Move host-env logic tests to the package layer, keep script tests focused on wrapper behavior and
  bare-interpreter proof, and remove remaining test-only dependency on `di_effect_stdlib`.
- Retire broken `just env-help` alias targets so the repo no longer points at unsupported bootstrap
  tokens.
- Converge public onboarding, runbook, README, and script-reference surfaces on the canonical host
  env so repo-local `uv` / `pip + venv` / Poetry dev setup is no longer presented as the primary
  development path.
- Record the behavior under the `kernel` capability and note the change in the unreleased changelog.

Out of scope:

- Replacing the canonical host-env manager contract (`micromamba` / `mamba` / `conda`) in this
  slice.
- Introducing `mise`, `direnv`, or another second authority for Python/PATH ownership in this slice.
- Full documentation convergence beyond the host-env and environment-setup surfaces touched here.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: change=repo kernel MUST keep the canonical host-env substrate bootstrap-safe and
  package-owned so clean interpreters can validate/apply the tracked host-env contract without the
  shared CLI runtime first; subject=host-env-substrate; reuse=reuse; facet:lifecycle=runtime;
  facet:surface=cli; facet:consumer=agent,human; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/env_contract.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/management.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/support/root.py`
  - `packages/di-effect-cli/src/di_effect_cli/doctor/commands/bootstrap_commands.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/bootstrap_runtime.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/control.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/sync/sdk.py`
  - `pixi.toml`
  - `justfile`
  - `tests/unit/di_effect_tooling/test_env_contract.py`
  - `tests/unit/di_effect_tooling/test_env_management.py`
  - `tests/unit/di_effect_tooling/test_repo_root.py`
  - `tests/unit/di_effect_tooling/repo/host_env/test_cli.py`
  - `tests/unit/di_effect_tooling/repo/host_env/`
  - `docs/operations/release/CHANGELOG.md`

- Interfaces, migrations, or operational risks:
- Existing host-env behaviors remain available through `di-effect env apply`,
  `di-effect env doctor`, and `di-effect env python --ensure`.
- `di-effect env python --ensure` no longer implies full requirements reinstall; use
  `di-effect env apply` for full convergence.
- `env doctor` now rejects stale or missing requirements-sync proof instead of relying on implicit
  `environment.yml` dependency preload.
- Script internals stop owning host-env logic; callers should treat package env management as the
  real owner.
- `mise` / `direnv` evaluation is explicitly deferred until the host-env substrate is singular and
  self-hosting.
- Public setup recipes now intentionally steer contributors away from repo-local dev virtualenvs.
