# Harden Decision Ledger Reference Validation

## Why

ADR and DEC ledgers now reject placeholder and broad-only evidence, but evidence can still name a
nonexistent body anchor or repository path. That leaves the ledger looking precise while carrying no
auditable support.

## What Changes

- Validate decision-ledger evidence as repository-local references.
- Require body anchors and file/path references to resolve during both historical record checks and
  `di-effect docs decision update`.
- Reject underspecified Authority Delta values that describe maintenance without saying what
  authority changed.
- Keep ADR and DEC on the same shared mechanism.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-ledger-reference-validation; reuse=extend; change=decision
  record ledgers MUST reject unresolved repository references, external evidence URLs, and
  maintenance-only Authority Delta text; facet:lifecycle=validation; facet:surface=docs,cli;
  facet:consumer=agent,human; facet:authority=repo-local

## Impact

- Existing ADR/DEC primary records must carry resolvable evidence references.
- Future semantic updates fail before writing if evidence points at a missing anchor or path.
- Generated decision artifacts remain derived from primary records.
