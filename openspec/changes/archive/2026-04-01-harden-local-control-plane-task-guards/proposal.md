# Proposal: Harden local control-plane task guards

## Why

The repository already surfaces that `python -m di_effect_cli.agents.cli` mutates local runtime
state first and only reports alignment with the configured `YouTrack` authority. That fixed the
visibility gap, but it did not close the remaining local-first safety gaps.

Two coordination failures were still possible inside the local mutation plane:

- operators could put a task into `blocked` without recording any explicit cause
- agents could claim work from a checkout that already carried another active task claim, or claim
  against foreign active file overlap that was not covered by a valid shared-file contract

Those gaps must fail closed before work begins. Otherwise the local-first runtime writes ambiguous
state that later provider projection or branch integration would inherit.

The repository already contains provider adapters and explicit mirror/probe scripts for
`YouTrack`. The main `agents` entrypoint still does not call those adapters implicitly, and that is
intentional: mixing local lease mutation with hidden external writes would create two mutation
planes inside one command path.

______________________________________________________________________

## What Changes

- Require `--reason` when `task add` or `move` places a task into `blocked`.
- Reject claims that reuse a checkout root already holding another active non-stale task claim.
- Reject claims when the target task overlaps foreign active claimed files without a valid
  `shared_files` plus `shared_file_owner_task_id` contract.
- Update tracked coordination docs to distinguish local runtime mutation from explicit provider
  mirror/projection flows.

Out of scope:

- auto-mirroring `task`, `claim`, `release`, or `note` into `YouTrack`
- changing `integration/dev` semantics or task-branch replay semantics
- replacing the current local-first control-plane with direct provider-backed mutation

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=local-first task lifecycle must fail closed on ambiguous
  blocked state and unsafe active claim overlap; facet:surface=agents-cli,docs;
  facet:lifecycle=planning,runtime; facet:authority=repo-local

______________________________________________________________________

## Impact

- `packages/di-effect-cli/src/di_effect_cli/agents/commands/task_contracts.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/cli_task_commands.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/claims.py`
- `tests/unit/di_effect_cli/test_agents_cli.py`
- `tests/unit/di_effect_cli/test_agents_commands.py`
- `rules/agents/agents.md`
- `rules/agents/coordination.md`

Operationally, the local-first runtime becomes stricter before lease creation and blocked-state
entry, while provider-backed `YouTrack` participation remains an explicit follow-up workflow rather
than an implicit side effect.
