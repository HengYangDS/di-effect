# Design: Generic Reference Labels

---

## Decision

Reuse the existing `reference-labels` validator and expand its generic-label set from `source` to
`source` plus `reference`.

The validator normalizes the full visible label, so `reference` is rejected only when it is the
entire label. Concrete labels such as `SSOT Reference Map`, `ADR-039`, or
`SQL-first extraction and loading` remain valid because they carry target identity.

---

## Boundary

- Archive skipping remains unchanged.
- The check remains a text-level visible-label guard, not a target classifier.
- Metadata keys such as `Reference map` are unaffected because they are not Markdown link labels.

---

## Validation

- Unit tests prove bare `reference` is rejected and concrete labels containing the word reference
  are accepted.
- `di-effect docs check content reference-labels` must fail before migration and pass after the live
  examples are rewritten.
