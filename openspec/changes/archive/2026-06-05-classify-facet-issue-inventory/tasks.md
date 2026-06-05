# Tasks: classify-facet-issue-inventory

---

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-06-05

---

## Change Preparation

- [x] 0.1 Confirm `facet_issues` remains compatibility detail inventory.
- [x] 0.2 Confirm active and archived invalid facet counts remain zero/diagnostic as expected.

---

## Implementation

- [x] 1.1 Add `facet_issue_inventory` JSON metadata.
- [x] 1.2 Render invalid facet metadata inventory in Markdown.
- [x] 1.3 Add focused snapshot payload test coverage.
- [x] 1.4 Add focused Markdown rendering test coverage.
- [x] 1.5 Preserve route resolution and profile-repair behavior.

---

## Validation

- [x] 2.1 Run focused routing snapshot and Markdown tests.
- [x] 2.2 Run OpenSpec validation gates.
- [x] 2.3 Run `di-effect repo openspec routing-signals`.
- [x] 2.4 Confirm active invalid facet inventory is zero while archived inventory remains counted.
