# Proposal: CLI Cyclopts Boundary Leaf Migration

---

## Why

The CLI framework policy declares Cyclopts as an active leaf-command pilot, and the first migrated
OpenSpec command proved the registry, help, smoke, and focused test path. The next useful slice is a
small semantic family rather than another isolated one-off command: private boundary checks are
governance leaf commands with bounded options, existing unit coverage, and regular policy execution.

This change migrates `di-effect repo check boundaries private-imports` and
`di-effect repo check boundaries private-symbol-access` from Typer app bindings to Cyclopts pilot
bindings while preserving their runtime check behavior.

## What Changes

In scope:

- Convert the private import and private symbol access boundary CLI modules from Typer app bindings
  to Cyclopts app bindings.
- Preserve each check's runtime runner and changed-scope/config/logging option semantics.
- Register both command-plane tool ids as `cyclopts_app`.
- Add both tool ids to the tracked Cyclopts pilot authority.
- Add focused Cyclopts entrypoint tests for the migrated commands.

Out of scope:

- Changing the global active CLI framework away from Typer.
- Migrating root command-plane composition.
- Migrating broad command families with passthrough argv tails or nested command groups.
- Removing Typer from runtime requirements.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=cli-framework-pilot-binding; reuse=extend; change=Cyclopts pilot leaf command
  bindings can cover a bounded semantic family when every migrated tool id is declared in the CLI
  framework authority, registered as `cyclopts_app`, and backed by command behavior parity evidence.

## Impact

- CLI framework authority:

  - `.config/tooling/repo/cli_framework.toml`

- Command registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- CLI implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/privacy/imports.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/privacy/symbol_access.py
    ```

- Tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/boundaries/test_private_imports.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/boundaries/privacy/test_symbol_access.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
