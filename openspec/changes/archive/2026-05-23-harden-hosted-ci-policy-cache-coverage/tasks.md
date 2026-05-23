# Tasks: Harden Hosted CI Policy Cache Coverage

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-05-23

---

## Change Preparation

- [x] 0.1 Confirm hosted CI cache boundary from remote policy timing evidence.
- [x] 0.2 Confirm capability routing and OpenSpec delta coverage.

---

## Implementation

- [x] 1.1 Add lightweight repo-owned policy cache roots and singleton files to hosted GitLab.
- [x] 1.2 Add the same policy cache surfaces to hosted GitHub.
- [x] 1.3 Initialize hosted cache paths without broad `var/cache` persistence.

---

## Validation

- [x] 2.1 Add focused tests for required and forbidden hosted policy cache paths.
- [x] 2.2 Run focused tests, template checks, OpenSpec checks, and changed-scope policy.
