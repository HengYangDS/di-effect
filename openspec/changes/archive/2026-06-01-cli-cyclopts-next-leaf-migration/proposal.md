# Proposal: CLI Cyclopts Next Leaf Migration

---

## Why

The repository has a governed Cyclopts pilot, but the pilot only proves a narrow branch-governance
cluster. To make the migration meaningful without converting the root command plane, the next step
should migrate one additional read-only leaf that exercises config/env preparation and command help
delegation.

`repo.changed-scope.paths` is a good next leaf: it is read-only, already has focused tests, and uses
bounded options (`--match-regex`, `--require-bound`) plus shared config/log-json controls.

## What Changes

In scope:

- Add `repo.changed-scope.paths` to the bounded Cyclopts pilot command set.
- Convert `di_effect_tooling.repo.changed_scope.cli.paths` from a Typer app to a Cyclopts app.
- Preserve existing command behavior, exit codes, config/env precedence, and root help delegation.
- Add focused tests for the Cyclopts binding and changed-scope paths behavior.

Out of scope:

- Global Typer-to-Cyclopts replacement.
- Migrating mutating branch commands such as `repo.branch.fast-forward`.
- Changing changed-scope governance semantics or manifest storage.
- Adding a second command surface or compatibility wrapper.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-changed-scope-paths-leaf; reuse=extend; change=the bounded
  Cyclopts pilot may include the read-only `repo.changed-scope.paths` command, and the command-plane
  proof gates must preserve help, exit-code, config/env, and behavior parity; facet:surface=cli;
  facet:lifecycle=validation

## Impact

- CLI policy:

  - `.config/tooling/repo/cli_framework.toml`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- Runtime implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/changed_scope/cli/paths.py`

- Tests:

  - `tests/unit/di_effect_tooling/repo/changed_scope/test_paths_cli.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`
