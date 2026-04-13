# Proposal: Retire Policy Alias Residue

______________________________________________________________________

## Why

The repository already has canonical policy surfaces for action profile contracts and import
boundary contracts. `layered_defaults_policy.py`, `internal_imports_policy.py`, and
`check_layered_defaults.py` preserve obsolete compatibility names over those canonical contracts,
which keeps duplicate naming shells alive after the real policy migration has already happened.

These aliases no longer carry behavior. They only restate canonical constants or delegate to the
canonical check entrypoint. Keeping them violates SSOT and residue-erasure goals while also leaving
stale tests and lint-baseline rows behind.

______________________________________________________________________

## What Changes

In scope:

- Remove the layered-defaults policy alias module.
- Remove the internal-imports policy alias module.
- Remove the layered-defaults alias check entrypoint.
- Remove alias-only tests and stale lint-baseline rows that reference removed files.
- Record the residue-erasure rule under the existing `kernel` capability and note the cleanup in the
  unreleased changelog.

Out of scope:

- Changing the canonical action profile contract or import boundary contract behavior.
- Renaming the canonical `check_action_profile_contracts.py` or `check_internal_imports.py`
  entrypoints.
- Rewriting archived historical documents.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: change=repo kernel MUST retire transitional policy alias modules and alias check
  entrypoints once canonical policy surfaces exist; subject=policy-alias-residue; reuse=reuse;
  facet:lifecycle=runtime,validation; facet:surface=cli,docs; facet:consumer=agent,human;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/layered_defaults_policy.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/internal_imports_policy.py`
  - `scripts/checks/check_layered_defaults.py`
  - `tests/unit/di_effect_tooling/test_internal_imports_policy.py`
  - `rules/lint/baselines/ruff-strict-baseline.json`
  - `docs/operations/release/CHANGELOG.md`

- Interfaces, migrations, or operational risks:

  - Any out-of-tree caller still using the alias modules or alias script MUST switch to the
    canonical action-profile or import-boundary contract surfaces.
  - No in-tree migration is expected because tracked consumers already use the canonical surfaces.
