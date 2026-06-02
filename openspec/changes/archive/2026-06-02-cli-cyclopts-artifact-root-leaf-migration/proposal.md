# Proposal: CLI Cyclopts Artifact Root Leaf Migration

---

## Why

Cyclopts migration should keep reducing real command-plane framework mixing inside already-started
leaf clusters. The artifacts policy cluster has `repo.check.artifacts.defaults` and
`repo.check.artifacts.noncanonical` on Cyclopts, while `repo.check.artifacts.root` uses the legacy
prepared Typer wrapper.

Migrating the remaining artifact-root leaf closes that local inconsistency without changing the root
CLI framework, adding wrapper modules, or broadening the global replacement decision.

## What Changes

In scope:

- Migrate `repo.check.artifacts.root` from the prepared Typer wrapper to a Cyclopts app binding.
- Keep root-artifact collection, tracked-under-ignored auditing, transient root-pycache cleanup, and
  volatile host chat handoff index cleanup owned by the existing module.
- Declare the tool id in the bounded Cyclopts pilot command set.
- Update the command registry, policy loader expectations, pilot tests, config wiring proof, and
  help-contract lock.

Out of scope:

- Global Typer replacement.
- Rewriting root artifact policy.
- Removing the existing volatile handoff auto-unstage behavior.
- Migrating CI, docs, quality, OpenSpec, or worktree-management command groups.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-artifact-root-leaf; reuse=extend; change=the
  artifact-root hygiene check joins the bounded Cyclopts pilot through synchronized policy,
  registry, help, smoke, and focused test evidence while preserving existing root-artifact policy
  behavior; facet:surface=cli; facet:lifecycle=validation

## Impact

- Policy:

  - `.config/tooling/repo/cli_framework.toml`

- Registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- Command module:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts/root.py`

- Tests and locks:

  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `resources/locks/cli-help-contract.lock.json`
