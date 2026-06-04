# Design: Pre-Push OpenSpec Profile Repair Format

---

## Decision

Use the existing repository Markdown formatter:

- `di-effect docs format markdown docs/guides/reference/openspec-profile-repair.md`
- `di-effect docs inventory sync`

The guide content remains unchanged; only formatter-owned ordered-list numbering and line wrapping
are normalized. The runbook registry CLI table remains generated from the command catalog.

## Rationale

The failing pre-push step was `Check markdown format (mdformat)` in the full policy. The correct
repair is to apply the same repo formatter named by the diagnostic. Hand editing the rendered list
shape would create unnecessary authoring variance.

The same fast-cached run detected stale CLI inventory rows and resolved them through the existing
generated-artifact reprobe. Keeping that generated block in the same task prevents the next
publication attempt from failing in a subsequent pre-push gate on the same composed branch
candidate.

## Validation

- Run docs fast on the formatted guide and change documents.
- Run CLI inventory check after generated inventory synchronization.
- Run OpenSpec strict validation and spec-delta checks.
- Run skill activation, skill scan/proof, and fast-cached policy.
- Archive the change and rerun post-archive gates before commit.
