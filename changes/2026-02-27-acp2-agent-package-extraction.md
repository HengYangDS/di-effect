# ACP-2 Agent Package Extraction

## Date

2026-02-27

---

## Summary

- Moved ACP-2 coordination core and command handlers into `di_effect_cli.agents`.
- Converted scripts/agents to thin CLI wrappers and centralized option validators.
- Normalized public API naming and docstrings per guidelines.
- Streamlined ACP-2 wrapper execution and task-state updates for clarity.

---

## Impacted Modules

- `scripts/agents/cli.py`
- `scripts/agents/README.md`
- `packages/di-effect-cli/src/di_effect_cli/agents/__init__.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/__init__.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/claims.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/commit.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/runtime.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/validators.py`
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

- None (behavior preserved; refactor only).

---

## Risks

- External imports of scripts/agents internals must switch to package modules.

---

## Validation

- python -m ruff check packages/di-effect-cli/src/di_effect_cli/agents scripts/agents
- python -m scripts.checks.check_module_layout
- python -m scripts.checks.check_cli_config
- python -m scripts.checks.check_cli_smoke

---

## Migration Notes

- CLI entrypoint remains `python -m scripts.agents.cli`; internal imports now resolve from
  `di_effect_cli.agents`.
