# Proposal: Core Computation Mypy Redundant Cast Removal

---

## Why

The upgraded mypy proof lane now reports a redundant cast in
`di_effect_core.computation.core.Computation.validate_dependencies`. The target value has already
been narrowed before the primitive-type branch, so the cast is no longer needed and blocks the full
type proof.

---

## What Changes

In scope:

- Remove the redundant cast from core computation dependency validation.
- Preserve the existing primitive dependency warning behavior and payload.

Out of scope:

- Changing dependency marker semantics.
- Changing computation execution behavior.
- Adding compatibility wrappers or alias surfaces.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=core-computation-mypy-redundant-cast; reuse=extend; change=Require core
  computation dependency-validation helpers to remain clean under the active mypy proof lane without
  redundant casts after type narrowing; facet:lifecycle=validation; facet:surface=cli;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-core/src/di_effect_core/computation/core.py`
  - `di-effect repo check quality mypy`

- Interfaces, migrations, or operational risks:

  - No public API or runtime behavior changes.
