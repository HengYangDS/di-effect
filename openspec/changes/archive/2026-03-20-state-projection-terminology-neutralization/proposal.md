---
id: CHG-20260320-state-projection-terminology-neutralization
status: accepted
owner: unassigned
date: 2026-03-20
summary: Neutralize residual legacy projection naming in active control-plane code paths by converging on state_projection contracts.
links:
  spec:
  decision:
ssot_refs: []
---

# State Projection Terminology Neutralization

---

## Summary

- Renamed active control-plane projection APIs from legacy-prefixed symbols to `state_projection*`.
- Updated diagnostics/status payload keys to the neutral `state_projection` contract.
- Updated board rendering labels from legacy projection wording to neutral `State projection` / `projection:`.
- Updated coordination runbook wording and unit tests to match the new neutral terminology.

---

## Why

- Remove residual legacy brand naming from active execution surfaces.
- Keep active control-plane semantics provider/tool agnostic.
- Align with local-first decoupling objective that active paths use semantic, non-brand identifiers.

---

## Spec Delta

- Active control-plane projection contract now uses `state_projection` naming in:

  - API/method names
  - status/diagnostics payload keys
  - board rendering labels

- No workflow policy, task lifecycle, or state transition semantics changed.
- This is a terminology and contract-surface neutralization pass; behavior is preserved.

---

## Risks

- Low to medium:

  - External scripts that parse legacy projection payload keys may break if they were not updated.
  - Operator familiarity cost during short transition window.

- Mitigations:

  - Unit tests updated for payload and board-output assertions.
  - Naming change isolated to active control-plane surfaces without changing transition logic.

---

## Validation

- `python -m pytest -q --no-cov tests/unit/di_effect_cli/test_agents_commands.py tests/unit/di_effect_cli/test_agents_core.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

- Revert the terminology-neutralization commit(s), restoring legacy projection symbols and payload keys.
- Rerun:

  - `python -m pytest -q --no-cov tests/unit/di_effect_cli/test_agents_commands.py tests/unit/di_effect_cli/test_agents_core.py`
  - `python -m scripts.run.run_doc_checks_fast`
  - `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Migration Notes

- Internal consumers: update references from legacy projection keys to `state_projection`.
- Human-readable board output now uses `State projection` / `projection:` labels.
- No data migration required.

---

## Evidence

- Evidence is provided by local command output listed under `Validation` and corresponding CI artifacts once pushed.

---

## Impacted Modules

- [packages/di-effect-cli/src/di_effect_cli/agents/state/projection.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/projection.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/board.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/board.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py)
- [rules/agents/coordination.md](../../../../rules/agents/coordination.md)
- [tests/unit/di_effect_cli/test_agents_commands.py](../../../../tests/unit/di_effect_cli/test_agents_commands.py)
- [tests/unit/di_effect_cli/test_agents_core.py](../../../../tests/unit/di_effect_cli/test_agents_core.py)
