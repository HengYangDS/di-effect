# Proposal: Surface Local Control Plane Mode

______________________________________________________________________

## Why

The repository now declares `youtrack` as the single-master work-tracking provider, but the daily
`python -m di_effect_cli.agents.cli` entrypoint still mutates local runtime state under
`var/tools/agents/*`. Without an explicit execution-mode surface, operators can wrongly assume that
local `task`, `claim`, `release`, or `note` commands already updated `YouTrack`.

The same ambiguity exists around `integration/dev`. The branch exists as a dedicated local landing
zone for replaying finished `task/*` work, but the current guidance does not state that purpose
clearly enough.

______________________________________________________________________

## What Changes

In scope:

- Add explicit execution-mode reporting to `agents doctor`, `agents status --json`, and generated
  board output so local mutation plane vs authority plane is visible.
- Align tracked coordination rules with the actual local-first `agents` runtime boundary.
- Clarify that `integration/dev` is the serialized local landing zone for replaying completed
  `task/*` branches into `dev`.

Out of scope:

- Direct provider-backed mutation from `python -m di_effect_cli.agents.cli`.
- Changing the single-master policy away from `youtrack`.
- Reworking task-branch replay, branch promotion, or claim storage semantics.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=local-first runtime surfaces must report mutation-plane vs
  authority-plane split explicitly; facet:surface=agents-cli,worktree

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py`
  - `packages/di-effect-cli/src/di_effect_cli/agents/commands/task_status.py`
  - `packages/di-effect-cli/src/di_effect_cli/agents/state/board.py`
  - `packages/di-effect-cli/src/di_effect_cli/agents/state/execution_mode.py`
  - `tests/unit/di_effect_cli/test_agents_commands.py`
  - `tests/unit/di_effect_cli/test_agents_core.py`
  - `rules/agents/agents.md`
  - `rules/agents/coordination.md`
  - `docs/guides/reference/ide-tooling.md`

- Interfaces, migrations, or operational risks:

  - Human and JSON diagnostics gain new execution-mode fields and warnings.
  - No provider API mutation is introduced; real `YouTrack` projection remains future work.
