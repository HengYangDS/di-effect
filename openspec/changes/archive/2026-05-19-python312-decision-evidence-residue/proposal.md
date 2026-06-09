# Python 3.12 Decision Evidence Residue Cleanup

## Why

The Python 3.12 epoch retired forwarding package surfaces, but decision staleness still
treated historical links in `Decision Change Ledger` authority-delta text as current evidence paths.
That made ADR-032 report missing `removed wrapper package` paths even though the active decision body and
evidence columns now point at `removed runtime package`.

## What Changes

- Derive decision graph evidence paths from ledger `Evidence` cells only.
- Preserve historical authority-delta text without turning old links into current missing-path
  blockers.
- Keep real repository paths in `Evidence` cells visible to decision graph, drift, and staleness
  checks.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-evidence-path-classification; reuse=extend; change=decision
  graph and staleness automation must classify evidence paths from ledger `Evidence` cells rather
  than historical ledger narration; facet:surface=docs,schema; facet:lifecycle=validation;
  facet:consumer=human,hybrid; facet:authority=repo-local

## Out of Scope

- Rewriting existing ADR/DEC history rows.
- Restoring deleted forwarding package files.
- Changing active Python 3.12 runtime module authority.
