# Design: Normalize Archived OpenSpec Task State

---

## Context

The repository already treats `read_openspec_tasks_status()` as the semantic owner for `tasks.md`
status parsing. Archive layout validation consumes that owner and requires archived changes to
declare `State: archived`.

The official wrapper already has the correct execution point for repo-local post-processing:
immediately after successful upstream archive and before post-archive repo-local guards. That point
is also already scoped by comparing archive directories before and after the official command.

---

## Decision

Add one small tasks-status text normalizer to the existing tasks-status owner. The normalizer
updates an existing `- State: ...` line to a caller-provided state and reports whether the text
changed.

Use that normalizer from the official wrapper only for `tasks.md` files inside newly created archive
directories. Run task-state normalization before Markdown line-break normalization so the existing
Markdown hygiene pass can still be the final text formatting step for new archive artifacts.

---

## Non-Goals

- Do not create a new archive lifecycle authority.
- Do not introduce a compatibility, foundation, or forwarding layer.
- Do not add a broad file rewriter for OpenSpec change artifacts.
- Do not repair missing `Status`, `Progress`, or checklist defects; validators should still report
  those as real archive quality failures.

---

## Validation

The proof surface is intentionally narrow:

- Unit-test the tasks-status normalizer for update, no-op, and missing-state cases.
- Unit-test the official wrapper to prove the live-spec guard observes normalized new archive state
  while pre-existing archives remain unchanged.
- Run OpenSpec strict validation, archive-layout, live-spec-diff, focused unit tests, and
  changed-scope policy before closeout.
