# Proposal: Fix decision conflicts registry tests

---

## Why

Decision conflict quality checks are registry-driven. Focused unit tests that build temporary
repository trees must seed the decision-family registry before writing ADR/DEC records, otherwise
they exercise an impossible repository shape and can silently miss the intended conflict findings.

## What Changes

In scope:

- Seed the decision-family registry in decision conflict quality tests before creating temporary
  decision records.
- Preserve coverage for consistent records, status ledger conflicts, and duplicate primary ids
  against the registry-backed discovery model.

Out of scope:

- Changing decision conflict discovery behavior.
- Reintroducing implicit ADR/DEC directory discovery as an authority source.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-conflict-registry-test-fixtures; reuse=extend;
  change=decision conflict validation tests seed the decision-family registry when constructing
  temporary repository records; facet:lifecycle=validation; facet:surface=docs
