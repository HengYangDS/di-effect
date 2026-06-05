# Tasks: separate-topology-invalid-facet-health

---

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-06-05

---

## Change Preparation

- [x] 0.1 Confirm topology health still reports archived invalid facets as resolution issues.
- [x] 0.2 Confirm compatibility key `invalid_facet_entries` remains total inventory.

---

## Implementation

- [x] 1.1 Add active and archived invalid-facet counters to topology health.
- [x] 1.2 Render active and archived invalid-facet topology counts in Markdown.
- [x] 1.3 Add focused snapshot topology health test coverage.
- [x] 1.4 Add focused Markdown topology health test coverage.
- [x] 1.5 Preserve routing and profile-repair outcomes.

---

## Validation

- [x] 2.1 Run focused routing snapshot and Markdown tests.
- [x] 2.2 Run OpenSpec validation gates.
- [x] 2.3 Run `di-effect repo openspec routing-signals`.
- [x] 2.4 Confirm active invalid facets are zero in topology health.
