# Proposal: Surface Local Control Plane Mode

---

## Why

The repository now declares `youtrack` as the single-master work-tracking provider, but the daily
`di-effect control-plane` entrypoint still mutates local runtime state under
`var/tools/control_plane/*`. Without an explicit execution-mode surface, operators can wrongly
assume that local `task`, `claim`, `release`, or `note` commands already updated `YouTrack`.

The same ambiguity exists around `integration/dev`. The branch exists as a dedicated local landing
zone for replaying finished `task/*` work, but the current guidance does not state that purpose
explicitly enough.

---

## What Changes

In scope:

- Add explicit execution-mode reporting to `agents doctor`, `agents status --json`, and generated
  board output so local mutation plane vs authority plane is visible.
- Align tracked coordination rules with the actual local-first `agents` runtime boundary.
- Clarify that `integration/dev` is the serialized local landing zone for replaying completed
  `task/*` branches into `dev`.

Out of scope:

- Direct provider-backed mutation from `di-effect control-plane`.
- Changing the single-master policy away from `youtrack`.
- Reworking task-branch replay, branch promotion, or claim storage semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=local-first runtime surfaces must report mutation-plane vs
  authority-plane split explicitly; facet:surface=agents-cli,worktree

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/control_plane/commands/operations/diagnostics/command.py
    ```

  - `packages/di-effect-cli/src/di_effect_cli/control_plane/commands/tasking/status.py`
  - `packages/di-effect-cli/src/di_effect_cli/control_plane/state/views/board.py`
  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/execution_mode.py
    ```

  - `tests/unit/di_effect_cli/test_control_plane_commands.py`
  - `tests/unit/di_effect_cli/test_control_plane_core.py`
  - `rules/agents/agents.md`
  - `rules/agents/protocol/coordination.md`
  - `docs/guides/reference/ide-tooling.md`

- Interfaces, migrations, or operational risks:

  - Human and JSON diagnostics gain new execution-mode fields and warnings.
  - No provider API mutation is introduced; real `YouTrack` projection remains future work.
