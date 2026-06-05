# Tasks: examples-index-navigation

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-06-06

---

## Change Preparation

- [x] 0.1 Inspect the current examples topology, leaf READMEs, and public example entrypoints.
- [x] 0.2 Confirm the existing repo-ontology requirement that governs semantic examples roots.
- [x] 0.3 Create an OpenSpec change for the navigation index delta.

---

## Implementation

- [x] 1.1 Rewrite `examples/index.md` around top-level subjects and data-platform leaves.
- [x] 1.2 Add missing public entrypoints and keep private support paths out of the index.
- [x] 1.3 Fix adjacent example navigation path references for docs path guidance.

---

## Validation

- [x] 2.1 Run `di-effect docs format markdown` for the touched examples navigation docs.
- [x] 2.2 Run `pre-commit run doc-checks-fast` for the touched examples navigation docs.
- [x] 2.3 Run OpenSpec validation and changed-scope hooks for the active change.
