# Proposal: Final Validation DocOS Sync

---

## Why

The final validation sweep can discover tracked generated artifact drift after earlier task branches
have been closed out. The primary checkout is the coordination root, so tracked drift discovered
there must be closed through a narrow task worktree rather than committed directly from `dev`.

This change records that rule and syncs the generated DocOS artifacts through a local task closeout.

---

## What Changes

In scope:

- Add BP-040 as the final validation worktree closeout blueprint.
- Register BP-040 in the active blueprint authority chain.
- Add a change-lifecycle requirement that final validation tracked drift must be closed through a
  task worktree and local closeout.
- Refresh DocOS generated artifacts after the new blueprint registration.

Out of scope:

- No unrelated worktree cleanup.
- No package, runtime, provider, or dependency change.
- No broad full-repo pre-commit run.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `change-lifecycle`: subject=final-validation-docos-sync; reuse=extend; change=add final validation
  tracked artifact drift closeout rule; facet:lifecycle=validation,closeout;
  facet:surface=docs,schema; facet:authority=repo-local; facet:consumer=agent,human,hybrid

---

## Impact

- Affected docs:

  ```text
  docs/operations/blueprint/README.md
  docs/operations/blueprint/bp-040-final-validation-worktree-closeout.md
  ```

- Affected specs:

  ```text
  openspec/specs/change-lifecycle/spec.md
  ```

- Operational risk:

  - Low. This is a docs/spec authority and generated-artifact sync change.
  - It narrows where final tracked drift may be committed.
