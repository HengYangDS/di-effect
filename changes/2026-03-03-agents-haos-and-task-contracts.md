# Strengthen DECP-2 Agent Contracts and HAOS Projection

## Date

2026-03-03

---

## Summary

- Expanded DECP-2 task contract fields with explicit `goal`, `acceptance`, `risk_budget`, and
  `owner` handling in task add/update flows.
- Added HAOS projection state module and integrated projection summaries/warnings into board and
  diagnostics outputs.
- Tightened commit workflow expectations around task file scope and synced related tests.
- Aligned agents module documentation wording from ACP-2 to DECP-2.

---

## Impacted Modules

- `packages/di-effect-cli/src/di_effect_cli/agents/**`
- `tests/unit/di_effect_cli/test_agents_commands.py`
- `tests/unit/di_effect_cli/test_agents_core.py`

---

## Spec Delta

- Updated DECP-2 operational behavior for task contract completeness and HAOS state projection in
  agent runtime outputs.

---

## Risks

- None.

---

## Validation

- `python -m pytest tests/unit/di_effect_cli/test_agents_commands.py -q --no-cov`
- `python -m pytest tests/unit/di_effect_cli/test_agents_core.py -q --no-cov`

---

## Migration Notes

- None.
