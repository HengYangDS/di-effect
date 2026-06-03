# Proposal: CLI Cyclopts CLI Proof Leaf Migration

---

## Why

The CLI framework policy treats Cyclopts as a bounded leaf-command pilot while Typer remains the
global active framework. Recent batches migrated command leaves that the policy gates consume, but
three CLI proof commands still run through Typer:

- `repo.check.cli.help-contract`
- `repo.check.cli.smoke`
- `repo.check.cli.completions`

These commands are the proof surface for help parity, public command smoke behavior, and completion
artifact parity. Leaving the proof surface itself on Typer weakens the feedback loop: Cyclopts
migrations are checked by commands that have not yet proven their own Cyclopts binding.

This change migrates the three CLI proof leaves to Cyclopts while preserving their existing runtime
owners, option semantics, cache controls, help lock behavior, smoke execution behavior, completion
generation behavior, and command-plane invocation shape.

## What Changes

In scope:

- Convert `repo.check.cli.help-contract` to a Cyclopts app binding.
- Convert `repo.check.cli.smoke` to a Cyclopts app binding.
- Convert `repo.check.cli.completions` to a Cyclopts app binding.
- Preserve positional path arguments for smoke and completions.
- Preserve help-contract `--write`, `--lock-path`, `--jobs`, and `--timeout`.
- Preserve smoke `--verbose`, `--jobs`, `--timeout`, `--version`, `--no-version`, `--cache`, and
  `--cache-path`.
- Preserve completions `--output-dir`, repeated `--shell`, positional source paths, `--cache`, and
  `--cache-path`.
- Preserve command-plane `--config`, `--config-section`, and `--log-json` plumbing for all three
  commands.
- Register all three command-plane tool ids as `cyclopts_app`.
- Add all three tool ids to the tracked Cyclopts pilot authority.
- Add focused Cyclopts entrypoint, registry, framework, help, and runtime behavior tests.
- Execute the actual proof commands after migration.

Out of scope:

- Changing the global active CLI framework away from Typer.
- Changing CLI inventory discovery, help semantic extraction, smoke execution, smoke cache,
  completion generation, completion cache, or command registry construction semantics.
- Changing root command-plane composition.
- Migrating unrelated CLI checks in this batch.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=cli-framework-pilot-binding; reuse=extend; change=Cyclopts pilot leaf command
  bindings can cover the CLI proof surface when registry declarations, CLI framework authority,
  entrypoint tests, help contracts, smoke checks, completion checks, and runtime command execution
  all agree.

## Impact

- CLI framework authority:

  - `.config/tooling/repo/cli_framework.toml`

- Command registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- CLI implementations:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/help_contract.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/smoke/control.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/completions.py`

- Tests:

  - `tests/unit/di_effect_tooling/repo/runtime/checks/cli/test_help_contract.py`
  - `tests/unit/di_effect_tooling/repo/runtime/checks/cli/test_smoke_cyclopts_entrypoint.py`
  - `tests/unit/di_effect_tooling/repo/runtime/checks/cli/test_completions_cyclopts_entrypoint.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
