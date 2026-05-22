# Tasks: Harden Archive Live-Spec Scope

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-05-22

---

## Change Preparation

- [x] 0.1 Create the OpenSpec change.
- [x] 0.2 Route the behavior to `change-lifecycle`.

---

## Implementation

- [x] 1.1 Extend the live-spec diff guard with same-capability delta scope validation.
- [x] 1.2 Preserve the existing explicit REMOVED/RENAMED scenario-deletion guard.
- [x] 1.3 Update archive skill instructions and interface metadata.
- [x] 1.4 Update skill proof closure validation for the live-spec guard.

---

## Validation

- [x] 2.1 Add focused unit coverage for matched and unmatched live-spec scope.
- [x] 2.2 Run focused tests, skill scan/proof, activation, archive-layout, live-spec-diff, and
  changed-scope tests.
