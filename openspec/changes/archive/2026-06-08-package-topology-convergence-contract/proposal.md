# Proposal: Package Topology Convergence Contract

---

## Why

BP-039 states that package topology is a derived shell and that package movement is valid only when
it deletes a duplicated dialect, names the owner, preserves core grammar, and names a deletion
target. That rule should not remain prose-only. Agents and maintainers need a small contract record
that rejects move/split/merge proposals lacking effect boundaries, injected clock/event bus
capabilities, evidence/Chronicle boundaries, or deletion targets.

---

## What Changes

In scope:

- Add `PackageTopologyConvergenceRecord`.
- Add validation for semantic owner, contract/IR owner, metadata/import-boundary update, proof
  command, deletion target, runtime effect boundary, injected `Clock`/`EventBus`, evidence boundary,
  Chronicle boundary, and forbidden steady-state residue.
- Add focused tests for valid runtime records and negative boundary cases.

Out of scope:

- No package moves.
- No package split or merge.
- No forwarding shell.
- No compatibility alias.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `package-isolation`: subject=package-topology-convergence-contract; reuse=extend; change=add a
  machine-checkable convergence record for package move, split, merge, or delete proposals so
  topology changes name semantic owner, core grammar boundary, proof command, deletion target, and
  forbidden steady-state residue before files move; facet:lifecycle=authoring,validation;
  facet:surface=schema; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/package/policy/topology/convergence.py
    tests/unit/di_effect_tooling/repo/package/policy/topology/test_convergence.py
    ```

- Interfaces, migrations, or operational risks:

  - This adds a policy contract helper only.
  - Existing package metadata and import-boundary checks are unchanged.
  - Future physical topology changes can reuse this record before moving files.
