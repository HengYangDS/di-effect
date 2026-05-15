# Tasks: extend-agentic-longrun-resume-context

---

## Status

- State: complete
- Progress: 12/12 completed
- Last Updated: 2026-05-15

---

## Preparation

- [x] 0.1 Confirm long-run checkpoint writer and archived contract exist.
- [x] 0.2 Define resume as a read-only projection over the same checkpoint schema.
- [x] 0.3 Scaffold OpenSpec change.

---

## Phase 1: Resume Reader

- [x] 1.1 Add checkpoint loading helper.
- [x] 1.2 Add `--resume-from` CLI path.
- [x] 1.3 Ensure resume mode does not write checkpoint or event files.

---

## Phase 2: Tests And Docs

- [x] 2.1 Add focused resume-mode tests.
- [x] 2.2 Update agentic workspace docs with resume command.
- [x] 2.3 Run targeted tests and scoped checks.

---

## Final Validation

- [x] 3.1 Run OpenSpec change validation.
- [x] 3.2 Archive OpenSpec and verify live specs.
- [x] 3.3 Update long-run checkpoint for the completed batch.
