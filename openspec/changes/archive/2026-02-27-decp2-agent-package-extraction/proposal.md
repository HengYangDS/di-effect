---
id: CHG-20260227-decp2-agent-package-extraction
status: accepted
owner: unassigned
date: 2026-02-27
summary: Moved DECP-2 coordination core and command handlers into `di_effect_cli.agents`.
links:
  spec:
  decision:
ssot_refs: []
---

# DECP-2 Agent Package Extraction

---

## Summary

- Moved DECP-2 coordination core and command handlers into `di_effect_cli.agents`.
- Converted scripts/agents to thin CLI wrappers and centralized option validators.
- Normalized public API naming and docstrings per guidelines.
- Streamlined DECP-2 wrapper execution and task-state updates for clarity.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `scripts/agents/cli.py`
- `scripts/agents/README.md`
- [$label](../../../../packages/di-effect-cli/src/di_effect_cli/agents/__init__.py)
- [$label](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/__init__.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/claims.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/claims.py)
- [$label](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/__init__.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/message.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/message.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/plan.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/plan.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/staging.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/staging.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/runtime.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/runtime.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/validators.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/validators.py)
- [$label](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/__init__.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/config.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/config.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/constants.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/constants.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/identity.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/identity.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/time.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/time.py)
- [$label](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/__init__.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/board.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/board.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/claims.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/claims.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/events.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/events.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/presence.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/presence.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/score.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/score.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/tasks.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/tasks.py)
- [$label](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/__init__.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/io/files.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/files.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/io/json.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/json.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/io/lock.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/lock.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/io/output.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/output.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/io/paths.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/paths.py)
- [$label](../../../../packages/di-effect-cli/src/di_effect_cli/agents/git/__init__.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/git/branches.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/git/branches.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/git/diff.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/git/diff.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/git/run.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/git/run.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/git/status.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/git/status.py)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- CLI entrypoint remains `python -m di_effect_cli.agents.cli`; internal imports now resolve from
  `di_effect_cli.agents`.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
