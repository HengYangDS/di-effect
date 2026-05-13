# Design: Harden Decision And Worktree Runtime Binding

---

## Context

Task-worktree creation is intentionally launched from a coordination checkout, but its post-create
actions initialize and sync the linked task worktree. Those actions must be target-bound. Relying on
`cwd` alone is insufficient because the public `di-effect` wrapper also observes environment values
from the parent process.

Decision updates are semantic authority events. The authoring command is now the canonical writer for
decision version metadata and ledger rows, so its generated text must be clean enough to commit
without hand repair.

---

## Goals / Non-Goals

**Goals:**

- Make post-create commands execute with target worktree `DI_EFFECT_REPO_ROOT`, `PYTHONPATH`, and
  PATH.
- Remove inherited `DI_EFFECT_PYTHON` so a primary-checkout interpreter does not force the target
  wrapper back to the wrong root.
- Make `docs decision update` preserve canonical Markdown structure and ledger table formatting.
- Keep the existing read-only quality checks separate from the mutating decision authoring command.

**Non-Goals:**

- Do not add process-killing behavior to single-writer checks.
- Do not change OpenSpec lifecycle or closeout semantics.
- Do not introduce compatibility wrappers or alternate command-plane entrypoints.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change <slug>`
  - `di-effect repo openspec official validate --changes`
  - `di-effect repo openspec official archive <slug> --yes`

- Repo-local extensions retained:

  - `di-effect repo task-worktree create`
  - `di-effect docs decision update`
  - ADR/DEC generated artifact and integrity checks

- Rejected parallel workflow:

  - Using primary-checkout environment inheritance as an implicit command routing mechanism. The
    post-create target is explicit and must be reflected in the child command environment.

---

## Decisions

- Post-create command helpers build an explicit env through `apply_pythonpath(root=worktree_root,
  bind_current_python=False)`.
- Post-create command helpers set `DI_EFFECT_REPO_ROOT` to the target worktree and remove
  `DI_EFFECT_PYTHON` from the child environment.
- Decision update frontmatter rendering uses empty scalar lines without trailing spaces and keeps one
  blank line before the H1.
- Decision update ledger insertion re-renders the ledger table around the inserted row so the latest
  row does not degrade table readability.

---

## Risks / Trade-offs

- Removing inherited `DI_EFFECT_PYTHON` means the target wrapper resolves its own pixi host env. If
  the target env is missing, the existing wrapper bootstrap path handles installation or reports the
  canonical env error.
- Re-rendering a ledger table can widen table columns when evidence paths are long. That is still
  preferable to ragged, partially formatted authority history.

---

## Migration Plan

- Add the target-bound post-create environment helper.
- Strengthen decision update rendering helpers.
- Update DEC-009 and DEC-011 semantic ledgers through the canonical update command.
- Refresh generated decision artifacts and validate the full decision-record gate set.

---

## Open Questions

- None.
