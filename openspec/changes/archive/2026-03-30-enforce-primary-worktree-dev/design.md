# Design: Task-scoped worktree coordination

______________________________________________________________________

## Summary

The mechanism is anchored on one invariant chain:

```text
task -> task_branch -> canonical task worktree -> live claim -> durable handoff
```

The branch key is the task id, not the agent id.
The claim file is the durable execution binding.
The handoff capsule is the durable cross-chat context surface.
The primary checkout remains a stable integration root and must not be repurposed as a task worktree.

______________________________________________________________________

## First Principles

- Concurrency must be keyed by the durable work unit.
  The durable work unit is the task, so branch and checkout identity must also be task-scoped.
- Isolation must be structural, not advisory.
  A linked worktree is the structural isolation boundary; board warnings alone are not enough.
- Shared state must still converge.
  Linked worktrees isolate edits, but claims, board state, dependencies, and handoffs must remain
  one shared runtime surface rooted at the primary checkout.
- Context must survive chat loss.
  Task progress, next action, evidence refs, and rollback hints must live in tracked task-scoped
  runtime artifacts rather than in transient conversation memory.
- Recovery must fail closed.
  If the current checkout, current branch, claim checkout root, or primary integration branch do not
  line up, commit flow must stop rather than trying to guess a safe repair.

______________________________________________________________________

## Mechanism

### Primary Checkout Guard

- Use `git worktree list --porcelain` plus the `.git` directory or file shape to distinguish the
  primary checkout from linked task worktrees.
- Treat the first integration branch from branch-promotion policy as the canonical expected primary
  branch.
- Allow repair only through the explicit `check_primary_worktree_branch --repair` path and only when
  the primary checkout is clean.

### Task Contract

- Persist `task_branch` on `task.add` and `task.update`.
- Normalize omitted branch values to `task/<task-id>` so the contract remains stable even when
  operators omit the explicit flag.
- Persist `depends_on_task_ids` and `context_refs` so related tasks communicate through durable task
  state instead of chat-local assumptions.

### Claim Binding

- Resolve claim context from the current checkout and the task branch contract.
- Record `checkout_root`, `checkout_branch`, `checkout_kind`, `primary_root`,
  `primary_expected_branch`, and `expected_checkout_root` in the claim lease.
- Reject claiming from the primary checkout, from the wrong branch, or while the primary checkout is
  already drifting.

### Shared State Root

- Keep `get_paths().root` bound to the current checkout root for git operations, relative paths, and
  checkout identity.
- Keep `get_paths().state_root` bound to the primary checkout root so `var/tools/agents/` remains a
  shared runtime surface across all linked worktrees.
- Resolve `base_dir`, claims, board files, and handoff artifacts from `state_root`, not from the
  current linked worktree.

### Durable Handoffs

- Write `var/tools/agents/handoffs/<task>.md` and `.json` under `state_root`.
- Store the same handoff refs plus `handoff_next_action` and `handoff_updated` back into task state
  through an explicit `task.handoff` event.
- Keep handoff content task-scoped so any new chat can resume from durable context without scanning
  prior conversations.

### Commit Guard

- Re-evaluate primary-checkout status during commit planning and execution.

- Reject commits when:

  - the primary checkout drifted away from the expected integration branch
  - the task was claimed from a different checkout root than the current one
  - the current branch does not match the task branch contract and the workflow is not allowed to
    repair that mismatch safely
  - running from the primary checkout would require switching the primary checkout onto a task
    branch

- Allow `branch_strategy=task` to auto-switch only inside non-primary linked worktrees and only when
  no foreign active claim shares that checkout.

- Keep branch isolation task-scoped; do not derive runtime branch identity from `agent_id`.

______________________________________________________________________

## Rationale

- Reusing claim leases as the durable binding avoids inventing a second checkout registry.
- Explicit task dependencies and context refs turn parallel execution ordering into data instead of
  relying on social convention.
- Durable handoff capsules provide the minimum viable cross-chat memory surface without promoting the
  local runtime state into normative SSOT.
- Separating `root` and `state_root` preserves correct git/worktree behavior while still giving all
  chats one durable coordination surface.
- Failing commit flow closed is safer than attempting hidden branch switches in a shared multi-chat
  environment.
