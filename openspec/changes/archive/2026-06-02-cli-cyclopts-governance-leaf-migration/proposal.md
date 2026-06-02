# Proposal: CLI Cyclopts Governance Leaf Migration

---

## Why

The CLI framework policy keeps Typer as the active global framework while allowing Cyclopts as a
bounded leaf-command pilot. Recent pilot batches proved one OpenSpec leaf and one boundary-check
semantic family. The next useful closure point is the governance policy boundary pair that still
uses direct Typer app bindings while the surrounding governance language and authority checks have
already moved to Cyclopts pilot bindings.

This change migrates `di-effect repo check governance public-api-registry` and
`di-effect repo check governance residue-boundary` to Cyclopts pilot leaf bindings while preserving
their runtime behavior, command-plane identity, and policy-gate usage.

## What Changes

In scope:

- Convert the public API registry and residue-boundary governance CLI modules from Typer app
  bindings to Cyclopts app bindings.
- Preserve each check's runtime runner and config/logging option semantics.
- Preserve residue-boundary changed-scope options, including `--changed-only`, `--full-scope`,
  `--include-tests`, and `--exclude-tests`.
- Register both command-plane tool ids as `cyclopts_app`.
- Add both tool ids to the tracked Cyclopts pilot authority.
- Add focused Cyclopts entrypoint tests for the migrated commands.

Out of scope:

- Changing the global active CLI framework away from Typer.
- Migrating root command-plane composition.
- Migrating broad callable or nested command groups.
- Removing Typer from runtime requirements.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=cli-framework-pilot-binding; reuse=extend; change=Cyclopts pilot leaf command
  bindings can cover governance policy boundary leaves when every migrated tool id is declared in
  the CLI framework authority, registered as `cyclopts_app`, and backed by entrypoint behavior
  parity evidence.

## Impact

- CLI framework authority:

  - `.config/tooling/repo/cli_framework.toml`

- Command registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- CLI implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/public_api/registry.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/boundaries/residue.py
    ```

- Tests:

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/policy/test_public_api_registry.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/policy/test_residue_boundary.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
