# Tasks: Skill Opportunity History Snapshots

---

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-05-25

---

## Change Preparation

- [x] 0.1 Confirm scanner history has a read path but no write path.
- [x] 0.2 Add an OpenSpec delta for the history snapshot requirement.

---

## Implementation

- [x] 1.1 Write a focused test proving non-check `skill-scan` creates a history snapshot.
- [x] 1.2 Write a focused test proving `skill-scan --check` does not create a history snapshot.
- [x] 1.3 Add the scanner history snapshot write using existing artifact helpers.

---

## Validation

- [x] 2.1 Run focused tests, skill scan/proof, OpenSpec checks, docs checks, activation routing, and
  changed-scope policy.
