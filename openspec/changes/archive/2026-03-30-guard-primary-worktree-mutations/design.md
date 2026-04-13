# Design: Guard primary worktree mutations

## Context

The repo already treats the primary checkout and linked task worktrees differently, but the
enforcement boundary was incomplete:

- `check_primary_worktree_branch` keeps the primary checkout pinned to `dev`;
- claim and commit coordination refuse task execution from the wrong checkout; but
- plain local git commit paths can still turn the primary checkout into an implementation workspace.

That is the root cause. The missing invariant is not branch naming alone. It is workspace role:
the primary checkout is a shared coordination root, not a place where tracked implementation
commits are created.

______________________________________________________________________

## Decisions

1. Enforce locally at pre-commit, not remotely.
   The closure rule must work in local-only repos with no GitLab or GitHub. Pre-commit is the
   earliest universal commit boundary shared by direct git and agent-driven commit flows.
1. Keep branch drift and mutation isolation as separate checks.
   `check_primary_worktree_branch` owns the `dev` anchor invariant. The new mutation check owns the
   commit-entry invariant. That keeps each guard MECE and easier to reason about.
1. Reuse shared runtime truth instead of re-deriving worktree roles in hooks.
   The mutation check reuses `evaluate_primary_worktree_branch(...)` and only adds one small staged
   file helper. Worktree identity remains SSOT in the shared runtime helper.
1. Close the loop at the agent entry surface as well.
   The hook is the hard stop. Tracked instructions in `AGENTS.md`, `rules/agents/agents.md`,
   `.aiassistant/rules/repo-baseline.md`, and the IDE workflow guide provide the earlier redirect so
   agents start in the right worktree instead of learning only at commit time.
1. Do not add remote-only or push-time policy.
   Push-time checks are too late and remote-only policy violates the local-first requirement. The
   repo should fail before commit creation, not after history already diverged.

______________________________________________________________________

## Verification

- `openspec validate --changes`
- `python -m pytest tests/unit/scripts/test_check_primary_worktree_mutation.py tests/unit/scripts/test_pre_commit_hook.py -q --no-cov`
- `python -m scripts.run.run_policy --mode fast --changed-only`
