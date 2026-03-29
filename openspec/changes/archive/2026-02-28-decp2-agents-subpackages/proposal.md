---
id: CHG-20260228-decp2-agents-subpackages
status: accepted
owner: unassigned
date: 2026-02-28
summary: Replaced the flat agents/core layout with `io`, `git`, and `state` subpackages.
links:
  spec:
  decision:
ssot_refs: []
---

# DECP-2 Agents Subpackage Refactor

---

## Summary

- Replaced the flat agents/core layout with `io`, `git`, and `state` subpackages.
- Moved constants/config/identity/time to top-level modules.
- Updated CLI wiring and tests to use new module paths.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `scripts/agents/cli.py`
- `scripts/agents/README.md`
- [$label](../../../../packages/di-effect-cli/src/di_effect_cli/agents/__init__.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/constants.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/constants.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/config.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/config.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/identity.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/identity.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/time.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/time.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/io/\*](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io)
- [packages/di-effect-cli/src/di_effect_cli/agents/git/\*](../../../../packages/di-effect-cli/src/di_effect_cli/agents/git)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/\*](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/\*](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands)
- [tests/unit/di_effect_cli/test_agents_core.py](../../../../tests/unit/di_effect_cli/test_agents_core.py)
- [tests/unit/di_effect_cli/test_agents_commands.py](../../../../tests/unit/di_effect_cli/test_agents_commands.py)

---

## Spec Delta

- None (behavior preserved; module layout refactor).

---

## Risks

- Import path churn in downstream tooling.
- Git helper tests now monkeypatch per-module git_run.

---

## Validation

- python -m ruff check packages/di-effect-cli/src/di_effect_cli/agents scripts/agents
  tests/unit/di_effect_cli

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
