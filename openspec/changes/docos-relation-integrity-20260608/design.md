# Design: docos-relation-integrity-20260608

## Decision

Implement relation integrity as a focused governance check that reads registry truth and reuses the
fact-ledger payload builder for normalized relation facts.

## Rationale

The fact ledger is a derived audit view. The check must run from registry input so it remains valid
even when generated artifacts are stale. Reusing the same payload builder keeps normalization logic
DRY while keeping authority in `docs/_meta/registry.toml`.

## Boundaries

- The check reports violations; it does not mutate registry metadata.
- The check enforces subject uniqueness, relation target validity, canonical owner eligibility, and
  supersession symmetry.
- Broader semantic classification is handled by cleanup phases that follow this gate.

## Alternatives Rejected

- Embedding failures in `docs artifacts control`: rejected because generation should remain a
  projection operation.
- Hand-validating relation metadata during cleanup: rejected because movement needs a repeatable
  gate.
