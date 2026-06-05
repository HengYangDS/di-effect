# Tasks: separate-invalid-facet-summary-counts

---

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-06-05

---

## Change Preparation

- [x] 0.1 Confirm invalid facet residuals are split by active and archived lifecycle state.
- [x] 0.2 Confirm compatibility field `invalid_facet_entries` remains total inventory.

---

## Implementation

- [x] 1.1 Add active and archived invalid-facet summary counters.
- [x] 1.2 Render active and archived invalid-facet summary counters in Markdown.
- [x] 1.3 Add focused snapshot summary test coverage.
- [x] 1.4 Add focused Markdown rendering test coverage.
- [x] 1.5 Preserve route resolution and profile-repair behavior.

---

## Validation

- [x] 2.1 Run focused routing snapshot and Markdown tests.
- [x] 2.2 Run OpenSpec validation gates.
- [x] 2.3 Run `di-effect repo openspec routing-signals`.
- [x] 2.4 Confirm active invalid facets are zero while archived diagnostics remain counted.
- [x] 2.5 Confirm archive readiness.
