# Proposal: CLI Cyclopts Governance Callback Metadata Fix

---

## Why

The governance leaf migration moved `residue-boundary` from a Typer callback named `run` to a
Cyclopts callback named `run_command` while preserving `run(args)` as the runtime API. A pre-push
changed-test gate found one governance checker still reflected the old callback signature and
therefore failed before publication.

This change hardens the metadata consumer so callback-default checks follow the active CLI callback
surface rather than a Typer-era function name.

## What Changes

In scope:

- Update opportunity discovery scope governance to inspect `residue_boundary_check.run_command` for
  the `include_tests` default.
- Keep a fallback path that reports a policy issue instead of raising `KeyError` when the callback
  no longer exposes the expected option.
- Add a focused regression test for the residue-boundary callback default.

Out of scope:

- Changing the migrated Cyclopts command behavior.
- Changing root command-plane composition.
- Adding a new CLI metadata registry.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=cli-framework-pilot-binding; reuse=extend; change=metadata consumers for
  Cyclopts pilot leaves must inspect the active CLI callback defaults, not stale Typer-era callback
  names.

## Impact

- Governance checker:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/scope/opportunity_discovery.py
    ```

- Tests:

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/policy/test_opportunity_discovery_scope.py
    ```
