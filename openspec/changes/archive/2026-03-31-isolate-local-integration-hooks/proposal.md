# Proposal: Isolate local integration plumbing from git hooks

## Why

The repository already requires a local-first promotion path: `task/* -> dev -> master` through a
dedicated integration worktree. That contract still leaked local nondeterminism because
`integrate_task_branch` replayed commits and fast-forwarded `dev` with ordinary git commands that
inherited any installed hooks.

That failure mode is structural:

- replay-time hooks can generate files unrelated to the replayed commit;
- those side effects can dirty the integration or primary worktree during plumbing itself; and
- local-first integration becomes less reliable than the repository contract claims.

This change hardens the local integration surface without weakening hooks for normal authoring and
push flows.

______________________________________________________________________

## What Changes

- resolve the concrete git directory for both primary checkouts and linked worktrees
- run internal integration replay and fast-forward git plumbing with an empty hook path so local
  hook side effects cannot mutate the worktree during branch promotion
- add regression coverage for linked-worktree `.git` indirection and hook-isolated command
  construction

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=local-first task-branch integration MUST isolate internal
  replay and fast-forward git plumbing from repository hooks so linked worktree promotion remains
  deterministic while ordinary authoring and push guardrails stay intact;
  facet:lifecycle=integration,validation; facet:surface=cli; facet:consumer=human,agent;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- `packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch_integration.py`
- `tests/unit/di_effect_tooling/test_task_branch_integration.py`
- `openspec/specs/control-plane-coordination/spec.md`
