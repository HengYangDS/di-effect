# Proposal: Enforce task-scoped worktree coordination

______________________________________________________________________

## Why

The real concurrency problem is not merely that the primary checkout can drift off `dev`.
The deeper failure mode is that three different identities can drift apart:

- the task contract that defines the work
- the checkout/worktree where edits are made
- the chat or agent session currently holding context

When those identities are not bound together, multiple AI chats can accidentally share one
checkout, commit from the wrong branch, lose the intended execution order between related tasks, or
depend on transient chat memory instead of durable handoff state.

The repository needs one task-scoped coordination mechanism that keeps the primary checkout pinned to
the canonical integration branch while also making task branch, task worktree, claim state, and
handoff context durable and machine-checkable.

______________________________________________________________________

## What Changes

In scope:

- keep the primary checkout pinned to the canonical integration branch and expose one explicit repair
  path
- share control-plane runtime state under the primary checkout root while preserving the current
  checkout root for git operations and relative-path decisions
- make `task_branch` part of the persisted task contract instead of deriving branch identity from
  the current chat or agent session
- bind live claims to one checkout root, checkout branch, checkout kind, and canonical expected task
  worktree path
- persist `depends_on_task_ids` and `context_refs` so parallel tasks can express execution order and
  shared context explicitly
- add durable task handoff capsules under the shared `var/tools/agents/handoffs/` runtime surface
  and project their metadata back into task status
- reject commit planning or execution when the primary checkout drifted, when a claim is used from a
  different checkout, or when branch/task alignment cannot be repaired safely inside the current
  worktree
- surface branch/worktree mismatches and shared-checkout contention in board, status, projection,
  and score analysis

Out of scope:

- automatic merge conflict resolution between task branches
- replacing `YouTrack`, `OpenSpec`, or the existing control-plane event log
- allowing agent-scoped branches to remain a concurrency-isolation primitive
- switching the primary checkout onto task branches during ordinary task execution

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=repo-local control-plane coordination MUST use task-scoped
  branch/worktree binding, durable handoff capsules, shared primary-root runtime state, and
  explicit dependency/context links while keeping the primary checkout pinned to the canonical
  integration branch;
  facet:lifecycle=runtime,validation; facet:surface=cli,task-board; facet:consumer=human,agent;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/worktree_runtime.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/worktree_runtime.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/io/paths.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/paths.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/commands/claims.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/claims.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/commands/validators.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/validators.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/commands/handoffs.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/handoffs.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/core/worktree.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/worktree.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/state/tasks.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/tasks.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/state/presence.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/presence.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/state/coordination.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/coordination.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/state/board.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/board.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/state/projection.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/projection.py)
  - [`packages/di-effect-cli/src/di_effect_cli/agents/state/score.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/score.py)
  - [`scripts/checks/check_primary_worktree_branch.py`](../../../../scripts/checks/check_primary_worktree_branch.py)
  - [`scripts/git/create_task_worktree.py`](../../../../scripts/git/create_task_worktree.py)
  - [`.githooks/post-checkout`](../../../../.githooks/post-checkout)
  - [`.githooks/pre-commit`](../../../../.githooks/pre-commit)
  - [`.githooks/pre-push`](../../../../.githooks/pre-push)
  - [`scripts/run/policy/step_catalog.py`](../../../../scripts/run/policy/step_catalog.py)
  - [`tests/unit/di_effect_tooling/test_worktree_runtime.py`](../../../../tests/unit/di_effect_tooling/test_worktree_runtime.py)
  - [`tests/unit/scripts/test_check_primary_worktree_branch.py`](../../../../tests/unit/scripts/test_check_primary_worktree_branch.py)
  - [`tests/unit/scripts/test_create_task_worktree.py`](../../../../tests/unit/scripts/test_create_task_worktree.py)
  - [`tests/unit/di_effect_cli/test_agents_cli.py`](../../../../tests/unit/di_effect_cli/test_agents_cli.py)
  - [`tests/unit/di_effect_cli/test_agents_core.py`](../../../../tests/unit/di_effect_cli/test_agents_core.py)
  - [`tests/unit/di_effect_cli/test_agents_commands.py`](../../../../tests/unit/di_effect_cli/test_agents_commands.py)

- Interfaces, migrations, or operational risks:

  - Existing task records that omit `task_branch` continue to normalize to `task/<task-id>` at
    runtime, but new or updated tasks persist the field explicitly.
  - Control-plane state now converges under the primary checkout root so linked worktrees share one
    board, claim set, and handoff surface.
  - Commits from the wrong checkout now fail fast instead of trying to recover implicitly, except
    that linked task worktrees may auto-switch to the target task branch only when no foreign claim
    shares that checkout.
  - Durable handoff files improve cross-chat recovery, but operators still need to keep task
    contracts and dependency links truthful.
