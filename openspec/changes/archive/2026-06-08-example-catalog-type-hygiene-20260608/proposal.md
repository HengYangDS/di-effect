# Proposal: Example Catalog Type Hygiene

---

## Why

The broad fast-cached policy lane failed because the example catalog retained a stale mypy
`type: ignore[arg-type]` suppression after the typed helper call no longer produced an argument-type
finding. Leaving stale suppressions in proof-owned catalog code turns policy output into avoidable
noise and weakens the expectation that mypy lanes report only active type risks.

## What Changes

In scope:

- Remove the stale mypy suppression from the example catalog single-path helper.
- Add proof-lane coverage that stale mypy suppressions in proof catalog helpers must be removed when
  mypy no longer requires them.

Out of scope:

- Changing example catalog records or derived public path sets.
- Changing mypy configuration or broad policy scope selection.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=example-catalog-type-hygiene; reuse=extend; change=Proof-owned
  example catalog helpers must remove stale mypy suppressions instead of preserving broad-policy
  noise; facet:lifecycle=validation; facet:surface=schema; facet:authority=repo-local

## Impact

- `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/example_catalog.py`
- `openspec/specs/proof-lane-execution/spec.md`
