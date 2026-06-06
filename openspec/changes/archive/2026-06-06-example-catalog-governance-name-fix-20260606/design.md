# Design: Example Catalog Governance Name Fix

---

## Context

`examples/current-state.md` described an active governance role, not a temporary state snapshot. The
full semantic naming gate blocks `current` in filenames because it ages poorly and encourages
time-relative authority.

## Decision

Rename the document to `examples/catalog-governance.md`. The new name describes the durable role:
catalog authority, issue closure ledger, and follow-up governance for examples.

Archived references are updated because they are path references to the active owner surface, not
historical prose that should preserve the old filename.

## Proof

Proof uses:

- semantic naming through `di-effect policy run --profile fast-cached --working-tree-scope`
- docs fast checks over the renamed file and references
- OpenSpec official validation and archive closeout
