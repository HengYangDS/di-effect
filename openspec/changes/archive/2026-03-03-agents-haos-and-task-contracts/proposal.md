---
id: CHG-20260303-agents-haos-and-task-contracts
status: accepted
owner: unassigned
date: 2026-03-03
summary: Expanded legacy control-plane v2 task contract fields with explicit `goal`, `acceptance`, `risk_budget`, and `owner` handling in task add/update flows.
links:
  spec:
  decision:
ssot_refs: []
---

# Strengthen legacy control-plane v2 Agent Contracts and HAOS Projection

---

## Summary

- Expanded legacy control-plane v2 task contract fields with explicit `goal`, `acceptance`, `risk_budget`, and
  `owner` handling in task add/update flows.

- Added HAOS projection state module and integrated projection summaries/warnings into board and
  diagnostics outputs.

- Tightened commit workflow expectations around task file scope and synced related tests.
- Aligned agents module documentation wording from ACP-2 to legacy control-plane v2.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-cli/src/di_effect_cli/agents/\*\*](../../../../packages/di-effect-cli/src/di_effect_cli/agents)
- [tests/unit/di_effect_cli/test_agents_commands.py](../../../../tests/unit/di_effect_cli/test_agents_commands.py)
- [tests/unit/di_effect_cli/test_agents_core.py](../../../../tests/unit/di_effect_cli/test_agents_core.py)

---

## Spec Delta

- Updated legacy control-plane v2 operational behavior for task contract completeness and HAOS state projection in
  agent runtime outputs.

---

## Risks

- None.

---

## Validation

- `python -m pytest tests/unit/di_effect_cli/test_agents_commands.py -q --no-cov`
- `python -m pytest tests/unit/di_effect_cli/test_agents_core.py -q --no-cov`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
