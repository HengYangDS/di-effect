# Proposal: cdc-deprecated-field-residue-removal

## Summary

Remove the CDC normalizer's retired field-alias rejection shell and extend residue-boundary so old
CDC event field aliases cannot return to active source.

## Problem

CDC event normalization already uses the canonical `pk`, `op`, `payload`, `hash`, `source_ts`,
`source_seq`, and `ingest_ts` schema. The normalizer still carried a special branch that looked for
old field aliases and raised a deprecated-field error.

That failure-only branch kept historical input names alive in active package code and tests.

## Scope

- Delete the retired CDC field-alias list and rejection helper.
- Update focused CDC normalization tests to stop asserting old names and deprecated-field failures.
- Extend residue-boundary to reject the removed CDC alias helper names, error message, and scoped
  old field-name markers.
- Update proof-baseline coverage for the removed CDC alias failure shell.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=cdc-field-alias-failure-shell-residue; reuse=extend; change=active
  residue-boundary rejects retired CDC field-alias failure shell markers.

## Non-Goals

- Changing canonical CDC event ordering, hashing, or PIT zipper behavior.
- Rejecting arbitrary CDC metadata fields that are not part of the canonical core schema.
- Removing historical archive records.
