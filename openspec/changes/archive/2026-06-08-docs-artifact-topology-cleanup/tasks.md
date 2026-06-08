# Tasks: Docs Artifact Topology Cleanup

---

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-06-09

---

## Implementation

- [x] 1. Remove empty tracked Sphinx static/template placeholder directories and config references.
- [x] 2. Clean canonical docs runtime output before Sphinx builds and reject source-tree output.
- [x] 3. Extend existing artifact hygiene policy to report legacy docs shell/output roots.

---

## Validation

- [x] 4. Add focused unit tests for config, cleanup, and artifact policy behavior.
- [x] 5. Run focused docs/OpenSpec/build checks and verify stale docs output is gone after rebuild.
