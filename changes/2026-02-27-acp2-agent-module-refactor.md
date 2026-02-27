# ACP-2 Agent Module Refactor

## Date

2026-02-27

---

## Summary

- Split ACP-2 agent CLI into focused modules under
  `packages/di-effect-cli/src/di_effect_cli/agents/` with thin `scripts/agents` wrappers.
- Kept command behavior intact while isolating config, state, and runtime helpers.
- Added a local README for the updated module layout.

---

## Impacted Modules

- `scripts/agents/agent.py`
- `scripts/agents/__init__.py`
- `scripts/agents/cli.py`
- `scripts/agents/README.md`
- `packages/di-effect-cli/src/di_effect_cli/agents/__init__.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/__init__.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/claims.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/commit.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/runtime.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/__init__.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/board.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/claims.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/config.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/constants.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/events.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/files.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/git.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/lock.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/paths.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/presence.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/score.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/state.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/time.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/core/utils.py`

---

## Spec Delta

- None (behavior preserved; structure refactor only).

---

## Risks

- Module boundaries may require minor import updates in downstream scripts.

---

## Validation

- python -m ruff check packages/di-effect-cli/src/di_effect_cli/agents scripts/agents
- python -m scripts.checks.check_cli_config
- python -m scripts.checks.check_cli_smoke
