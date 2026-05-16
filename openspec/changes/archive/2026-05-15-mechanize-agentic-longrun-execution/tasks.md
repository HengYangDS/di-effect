# Tasks: mechanize-agentic-longrun-execution

---

## Status

- State: archived
- Progress: 20/20 completed
- Last Updated: 2026-05-15

---

## Preparation

- [x] 0.1 Reuse linked `task/*` worktree from current local `dev`.
- [x] 0.2 Read autonomy runtime, transition workcell, command-plane registry, and agent surface
      specs.
- [x] 0.3 Scaffold OpenSpec change.
- [x] 0.4 Define long-run execution boundary and artifact shape.

---

## Phase 1: Long-Run Contract

- [x] 1.1 Add autonomy long-run artifact constants.
- [x] 1.2 Add checkpoint payload builder and summary projection.
- [x] 1.3 Add event append and latest checkpoint write behavior.
- [x] 1.4 Validate and report Phase 1 completion.

---

## Phase 2: Command Plane

- [x] 2.1 Add `di-effect repo autonomy longrun` CLI.
- [x] 2.2 Register the command in the autonomy runtime registry extension.
- [x] 2.3 Add registry lookup and command text tests.
- [x] 2.4 Validate and report Phase 2 completion.

---

## Phase 3: Tests And Docs

- [x] 3.1 Add focused unit tests for payload and CLI artifact writes.
- [x] 3.2 Update agentic workspace docs with long-run usage.
- [x] 3.3 Update live spec through OpenSpec archive flow.
- [x] 3.4 Validate and report Phase 3 completion.

---

## Final Validation

- [x] 4.1 Run targeted autonomy and command-plane tests.
- [x] 4.2 Run OpenSpec change validation.
- [x] 4.3 Run scoped policy checks needed for touched files.
- [x] 4.4 Archive OpenSpec and prepare task closeout summary.
