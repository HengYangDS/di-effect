# Proposal: decision-ledger-legacy-impact-removal

## Summary

Remove ADR/DEC Decision Change Ledger five-cell parsing compatibility and the one-time Impact-column
migration allowance from active tooling, tests, and live specification authority.

## Problem

Decision Change Ledger rows are canonical six-cell rows with `Version`, `Date`, `Change Class`,
`Authority Delta`, `Impact`, and `Evidence`. Active parsing and diff-guard code still accepted the
former five-cell shape by treating the final cell as evidence and allowed a no-version-bump edit
that only filled missing Impact cells.

Those branches kept a completed schema migration alive as active behavior.

## Scope

- Parse Decision Change Ledger rows only when the canonical six cells are present.
- Remove the diff-guard exemption for Impact-column migration.
- Update decision-record tests to use canonical six-cell rows and reject five-cell rows.
- Extend residue-boundary and proof-baseline coverage for retired decision-ledger migration markers.
- Update document-lifecycle authority to remove the expired migration budget.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-ledger-canonical-rows; reuse=tighten; change=remove
  completed Impact-column migration allowance from diff-guard authority.
- `proof-baseline`: subject=decision-ledger-legacy-impact-residue; reuse=extend; change=active
  residue-boundary rejects retired ledger migration markers.

## Non-Goals

- Removing evidence-only path repair for moved repository evidence references.
- Changing generated ADR/DEC artifact formats.
- Rewriting archived historical change records.
