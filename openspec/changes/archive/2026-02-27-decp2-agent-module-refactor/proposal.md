---
id: CHG-20260227-decp2-agent-module-refactor
status: accepted
owner: unassigned
date: 2026-02-27
summary: Split DECP-2 agent CLI into focused modules under `packages/di-effect-cli/src/di_effect_cli/agents/` with thin `scripts/agents` wrappers.
links:
  spec:
  decision:
ssot_refs: []
---

# DECP-2 Agent Module Refactor

---

## Summary

- Split DECP-2 agent CLI into focused modules under
  `packages/di-effect-cli/src/di_effect_cli/agents/` with thin `scripts/agents` wrappers.

- Kept command behavior intact while isolating config, state, and runtime helpers.
- Added a local README for the updated module layout.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `scripts/agents/agent.py`
- `scripts/agents/__init__.py`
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
- [$label](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/__init__.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/board.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/board.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/claims.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/claims.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/config.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/config.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/constants.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/constants.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/events.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/events.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/io/files.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/files.py)
- [$label](../../../../packages/di-effect-cli/src/di_effect_cli/agents/git/__init__.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/git/branches.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/git/branches.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/git/diff.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/git/diff.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/git/run.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/git/run.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/git/status.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/git/status.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/io/lock.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/lock.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/io/paths.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/paths.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/presence.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/presence.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/score.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/score.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/tasks.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/tasks.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/time.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/time.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/io/output.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/output.py)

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

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
