# Proposal: CLI Cyclopts Backup Residue Leaf Migration

---

## Why

Cyclopts migration should continue through real command-plane leaves instead of stopping after one
artifact command. The artifacts policy cluster now has `repo.check.artifacts.defaults`,
`repo.check.artifacts.noncanonical`, and `repo.check.artifacts.root` on Cyclopts, while
`repo.check.artifacts.backup-residue` remains a legacy callable wrapper.

Migrating this final artifacts leaf closes the local framework split for the artifacts cluster
without changing the root CLI framework or broadening the global replacement decision.

## What Changes

In scope:

- Migrate `repo.check.artifacts.backup-residue` to a Cyclopts app binding.
- Preserve tracked backup-artifact detection, runtime residue cleanup, disposable `var/` cleanup,
  and git-stash residue reporting owned by the existing module.
- Declare the tool id in the bounded Cyclopts pilot command set.
- Update the command registry, pilot tests, config wiring proof, root-issue contract expectations,
  and help-contract lock.

Out of scope:

- Global Typer replacement.
- Rewriting backup/residue policy.
- Removing cleanup behavior from the existing check.
- Migrating task closeout, branch promotion, CI, OpenSpec, docs, or worktree-management command
  groups.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-backup-residue-leaf; reuse=extend; change=the
  backup-residue artifact hygiene check joins the bounded Cyclopts pilot through synchronized
  policy, registry, help, smoke, and focused test evidence while preserving existing backup and
  runtime residue behavior; facet:surface=cli; facet:lifecycle=validation

## Impact

- Policy:

  - `.config/tooling/repo/cli_framework.toml`

- Registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- Command module:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts/backup_residue.py
    ```

- Tests and locks:

  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/contracts/test_root_issue.py`
  - `resources/locks/cli-help-contract.lock.json`
