---
id: CHG-20260227-decp2-jsonl-toml-only
status: accepted
owner: unassigned
date: 2026-02-27
summary: Added JSONL output mode for DECP-2 commit/autopilot automation.
links:
  spec:
  decision:
ssot_refs: []
---

# DECP-2 JSONL Output and TOML-Only Configs

---

## Summary

- Added JSONL output mode for DECP-2 commit/autopilot automation.
- Added JSONL output mode for DECP-2 doctor/focus output.
- Removed DECP-2 JSON migration helper; TOML-only is enforced.
- Removed JSON config loading; DECP-2 config files are TOML-only.
- Refactored DECP-2 CLI internals into helper/command modules for maintainability.
- Split DECP-2 commit automation into a dedicated command module.
- Documented commit plan JSON output and TOML-only config policy.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `scripts/agents/cli.py`
- [$label](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/__init__.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/message.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/message.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/plan.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/plan.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/staging.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/staging.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/runtime.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/runtime.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/config.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/config.py)
- [rules/agents/coordination.md](../../../../rules/agents/coordination.md)
- `docs/ssot/guides/reference/runbook-registry.md`

---

## Spec Delta

- DECP-2 commit/autopilot/doctor/focus now support `--json-lines` for JSONL output.
- DECP-2 config files are TOML-only; JSON configs are no longer supported.

---

## Risks

- Existing JSON configs must be converted to TOML before use.

---

## Validation

- python -m ruff check packages/di-effect-cli/src/di_effect_cli/agents scripts/agents
- python -m scripts.checks.check_cli_config

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Convert JSON configs to TOML manually (no migration helper).

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
