# Tasks: Docs Structure Boundary Hardening

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-06-09

---

## Change Preparation

- [x] 0.1 Confirm current docs tree has no empty directories, `.gitkeep` placeholders,
  `docs/_build/`, or flat files under `docs/planning/archive/`.
- [x] 0.2 Route the change to `document-lifecycle` rather than a new docs framework.

---

## Implementation

- [x] 1.1 Extend the existing structure-boundary check for planning archive filename shape.
- [x] 1.2 Add regression tests for empty output roots, planning archive root flat files, planning
  archive filename shape, and policy catalog mode coverage.
- [x] 1.3 Clarify canonical test-entry guidance in onboarding and refresh generated DocOS metadata.

---

## Validation

- [x] 2.1 Run focused tests for docs structure boundaries, docs policy catalog, and harness trigger
  applicability.
- [x] 2.2 Run docs structure, docs fast, and changed-scope policy gates.
