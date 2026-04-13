# Proposal: Harden shared-worktree multi-agent coordination

## Why

The repository already has useful control-plane primitives for multi-agent work:

- task claims and TTL-based leases;
- `task.files` scoping;
- overlap scoring and board/projection views;
- `git.lock` serialization for critical git sections; and
- task-scoped commit planning and autopilot loops.

That is enough for single-agent or loosely parallel flows, but it is not enough for the user's
actual operating model: multiple PyCharm AI Chat windows sharing one repository worktree.

The main gaps are:

- shared-worktree branch switching can silently disrupt other active agents;
- file overlap is treated as a generic warning instead of a typed coordination contract;
- shared files do not have an enforceable owner task;
- commit rhythm is not observable from task metadata; and
- push automation has no pacing, so expensive pre-push work can herd.

At the architecture level, the boundaries also need to stay explicit:

- `OpenSpec` owns normative coordination invariants and capability contracts;
- `YouTrack` owns durable executable task state and ownership transitions; and
- the local control-plane owns workspace-local git safety, leases, and convenience views.

This change strengthens the third layer without promoting it into a new SSOT.

______________________________________________________________________

## What Changes

- Add shared-worktree coordination metadata to control-plane tasks:
  `shared_files`, `shared_file_owner_task_id`, and `commit_cadence_minutes`.
- Classify file overlap into:
  blocked overlap, valid shared overlap, and invalid shared ownership.
- Reject commits to shared files by non-owner tasks.
- Reject shared-worktree branch switching when foreign active claims exist.
- Defer push automation behind a cooldown gate instead of turning every commit into an immediate
  push attempt.
- Surface cadence drift, push pending state, and shared-file ownership through diagnostics, status,
  and board views.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: primary invariant=workspace-local multi-agent coordination stays safe under shared-worktree execution without replacing `OpenSpec` or `YouTrack` as higher-order authorities; change=control-plane tasks can declare shared files and a single shared-file owner task, commit flow blocks unsafe shared-worktree branch switching, push automation is cooldown-gated, and diagnostics expose commit-cadence/push/overlap state; facet:lifecycle=implementation; facet:surface=cli; facet:consumer=agent,human; facet:authority=repo-local

______________________________________________________________________

## Impact

- [openspec/specs/control-plane-coordination/spec.md](../../../specs/control-plane-coordination/spec.md)
- [`rules/guidelines/quick_reference.md`](../../../../rules/guidelines/quick_reference.md)
- [.config/tooling/agents/git.toml](../../../../.config/tooling/agents/git.toml)
- [.config/tooling/agents/git.unattended.toml](../../../../.config/tooling/agents/git.unattended.toml)
- [.config/tooling/agents/profiles/interactive.toml](../../../../.config/tooling/agents/profiles/interactive.toml)
- [.config/tooling/agents/profiles/unattended.toml](../../../../.config/tooling/agents/profiles/unattended.toml)
- [packages/di-effect-cli/src/di_effect_cli/agents/cli.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/cli.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/plan.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/plan.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/tasks.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/tasks.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/coordination.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/coordination.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/score.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/score.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/board.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/board.py)
- [tests/unit/di_effect_cli/test_agents_commands.py](../../../../tests/unit/di_effect_cli/test_agents_commands.py)
- [tests/unit/di_effect_cli/test_agents_core.py](../../../../tests/unit/di_effect_cli/test_agents_core.py)
