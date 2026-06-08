# Change: Harness Worktree Hygiene Trigger

---

## Why

The agent-harness cleanup work exposed a concrete failure mode: closed or superseded handoff
worktrees can remain as dirty local task surfaces after the relevant commits have already reached
`dev`. That residue is not remote-publishable work, but it still confuses agent planning, closeout,
and evidence interpretation.

## What Changes

- Add `dirty-handoff-worktree-residue` as a required review trigger.
- Route the trigger to the `task-worktrees` harness surface.
- Bind the trigger to repository proof refs that explain local task worktree and branch closeout
  rules.
- Keep the change as harness map governance; do not mutate or delete unrelated task worktrees.

## Non-Goals

- Do not add automatic deletion of task worktrees.
- Do not change local-only branch publication rules.
- Do not inspect or edit other agents' task worktrees.
