# Proposal: OpenSpec Archive Consistency Task Scope

---

## Why

The archived delta consistency guard catches missing live-spec synchronization during task closeout,
but primary `dev` can be many local commits ahead of its upstream. Running the same archive semantic
check on primary can rescan unrelated archived deltas from local history and report drift that is
outside the current task.

This change keeps the semantic guard where it is useful: linked `task/*` worktrees during local
closeout. Primary still runs live spec scope and scenario retention checks without treating the
whole unpushed archive history as the current task surface.

---

## What Changes

In scope:

- Keep archived delta semantic consistency enabled for `task/*` branch execution.
- Disable that semantic archive-history check for non-task branch CLI execution.
- Preserve archive delta paths as normal delta scope evidence for live spec changes.
- Add focused regression coverage and update the accepted `openspec-validation` spec.

Out of scope:

- Scanning all historical archive drift.
- Removing the task closeout archive consistency guard.
- Changing official OpenSpec archive semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-archive-consistency-task-scope; reuse=extend;
  facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local; change=archive delta
  semantic consistency is scoped to task worktree closeout rather than primary dev history scans.

---

## Impact

- Affected code/tests:

  - `di-effect repo openspec check live-spec-diff`.
  - Focused live-spec-diff CLI tests.
  - Generated quality tooling inventory projection.
  - The `openspec-validation` capability spec and archived change record.

- Interfaces, migrations, or operational risks:

  - Task worktree closeout still catches archive/live semantic mismatch.
  - Primary `dev` final gates no longer fail on unrelated local archive history.
