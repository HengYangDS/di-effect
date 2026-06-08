# Proposal: docos-relation-integrity-20260608

## Summary

Add a DocOS registry relation-integrity gate so subject-authority metadata remains SSOT, MECE, and
safe for documentation movement.

---

## Why

The fact ledger exposes registry relation facts, but cleanup phases need a blocking gate for the
relation errors that would corrupt authority. Without a governance check, a document move can leave
broken derived links, duplicated canonical subject owners, or one-way supersession metadata.

---

## What Changes

- Add `di-effect docs check governance relation-integrity`.
- Validate unique canonical subject owners.
- Reject canonical ownership on archived, deprecated, superseded, derived, or historical rows.
- Validate that path-like relation targets are registered and exist.
- Require `supersedes` and `superseded_by` relation pairs to be symmetric.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-relation-integrity; reuse=extend; change=DocOS governance
  validates subject-authority relation metadata before cleanup phases depend on it;
  facet:lifecycle=validation; facet:surface=docs,schema; facet:authority=repo-local

---

## Non-Goals

- Auto-fixing registry metadata.
- Rewriting existing document prose.
- Expanding canonical subject coverage to every document in this phase.
