# Design: Harden shared-worktree multi-agent coordination

## Context

The repository has three different coordination layers and they must not collapse into one:

1. `OpenSpec` defines the normative contract:
   what invariants must hold, what behavior is allowed, and what capability changed.
1. `YouTrack` defines durable executable work state:
   task ownership, dependencies, status transitions, and closure evidence.
1. The local control-plane defines workspace-local runtime coordination:
   leases, board views, overlap hints, commit planning, and git safety inside one checkout.

The user's environment is not "many isolated repos". It is "many PyCharm windows on one worktree".
That changes the failure mode. The hardest problem is no longer only task overlap. It is that one
agent can change the branch or push cadence for everyone else sharing the same filesystem state.

The repository already contains the right primitives to extend instead of replace:

- claim files under `var/tools/agents/claims/`;
- task metadata with `task.files`;
- `git.lock` serialization;
- board/projection/doctor/focus surfaces;
- commit planning and autopilot; and
- JSONL event history with commit/push notes.

The design therefore stays local-first and incremental.

______________________________________________________________________

## Decisions

1. Keep authority layering strict.
   `OpenSpec` remains the contract authority, `YouTrack` remains durable execution authority, and
   the local control-plane remains a workspace-local enforcement/runtime layer only.
1. Reuse task metadata instead of inventing a second scheduler.
   The smallest sufficient extension is to add:
   `shared_files`, `shared_file_owner_task_id`, and `commit_cadence_minutes` to task state.
1. Model shared files as owned integration points.
   A file can overlap across tasks only when every participating task explicitly declares it in
   `shared_files` and every declaration resolves to the same `shared_file_owner_task_id`.
   The shared-file owner task is the only task allowed to commit that shared file.
1. Keep blocked overlap and shared overlap distinct.
   Generic overlap is not enough.
   The control-plane must distinguish:
   blocked overlap, invalid shared ownership, and valid shared ownership.
1. Fail early on shared-worktree branch switching.
   If the current worktree branch differs from the target task/agent branch and foreign active
   claims exist, automatic checkout is unsafe and must fail.
   The safe escape hatches are:
   `branch_strategy=none` or isolated worktrees.
1. Treat push pacing as a runtime coordination problem, not a spec/execution truth.
   Push attempts remain serialized by git critical sections, but a cooldown gate smooths remote
   push cadence so expensive pre-push work does not herd across many agents.
   Commits may succeed while push is deferred.
1. Make cadence observable from existing event history.
   Commit and push notes already exist in the event stream.
   Task state should project `last_commit_ts` and `last_push_ts`, then diagnostics can report:
   cadence drift and push pending state without adding a second event source.
1. Acknowledge the hard limit of one shared worktree.
   Same-file live editing in multiple IDE windows cannot be fully solved by git guardrails alone.
   This change governs commit/push safety and recovery.
   Full non-interrupting isolation still requires per-agent worktrees.

______________________________________________________________________

## Borrowed Patterns

- Shared-file ownership: one owner task for intentionally shared files.
- Merge queue pacing: pushes are serialized and cadence-gated instead of instantly fanning out.
- Lease-based concurrency: active claims remain the runtime truth for hard conflict gating.
- Workspace isolation as the gold standard: shared-worktree safety is a guarded fallback, not the
  ideal topology.

______________________________________________________________________

## Verification

- `openspec validate --changes`
- `python -m pytest tests/unit/di_effect_cli/test_agents_commands.py tests/unit/di_effect_cli/test_agents_core.py`
- `python -m ruff check packages/di-effect-cli/src/di_effect_cli/agents tests/unit/di_effect_cli`
- `python -m scripts.run.run_policy --mode fast --changed-only`
