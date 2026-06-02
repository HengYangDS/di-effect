# Proposal: CLI Cyclopts Boundary Root Issue Leaves

---

## Why

Cyclopts pilot coverage has reached layout, artifact, path, dependency, governance, and
command-surface leaves, but several no-argument boundary checks still use the legacy callable
binding even though their behavior is exactly the already-proven root issue-check shape. Keeping
those leaves behind delays the bounded framework evidence the command-plane policy needs, while
adding no useful separation.

This batch migrates only boundary checks whose public behavior is a no-argument root issue check.
The path-taking execution-surface private-access check stays out of scope so positional argument
behavior can be handled in a separate adapter batch.

## What Changes

In scope:

- Migrate `repo.check.boundaries.execution`, `repo.check.boundaries.generic-private-slabs`,
  `repo.check.boundaries.require-callable`, and `repo.check.boundaries.text` to Cyclopts app
  bindings.
- Preserve each check's existing collectors, hints, cache behavior, usage text, and public
  `di-effect repo check boundaries ...` command path.
- Declare the four command ids in the bounded Cyclopts pilot command set.
- Update the command registry, CLI framework policy proof, config wiring proof, callable-contract
  expectations, catalog tests, and help-contract lock.

Out of scope:

- Global Typer replacement.
- Migrating `repo.check.boundaries.execution-surface-private-access` or other positional path
  boundary commands.
- Rewriting boundary collector logic, cache fingerprinting, or issue rendering.
- Changing Python runtime floor, portability lanes, dependency posture, or CI layout.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-boundary-root-issue-leaves; reuse=extend;
  change=four no-argument boundary root issue checks join the bounded Cyclopts pilot through
  synchronized policy, registry, help, smoke, and focused test evidence while preserving their
  existing issue collection and cache behavior; facet:surface=cli; facet:lifecycle=validation

## Impact

- Policy:

  - `.config/tooling/repo/cli_framework.toml`

- Registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- Command modules:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/execution/boundary.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/privacy/generic_slabs.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/callables/requirements.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/content/text.py
    ```

- Tests and locks:

  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_registry_catalog.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/contracts/test_root_issue.py`
  - `resources/locks/cli-help-contract.lock.json`
