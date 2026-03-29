---
id: CHG-20260321-handoff-recovery-contract-gate
status: accepted
owner: codex
date: 2026-03-21
summary: Productize handoff recoverability as a generated artifact plus policy gate.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md
  - docs/local-first-decoupling-blueprint/bp-021-problem-triggered-execution-and-handoff-hardening-plan.md
---

# Handoff Recovery Contract Gate

---

## Summary

Added a dedicated handoff recovery contract flow with one generator and one checker, and wired both
into `run_policy`.

---

## Why

Checkpoint and handoff recoverability was documented but not enforced as a first-class gate. This
made continuity quality dependent on manual discipline.

---

## Impacted Modules

- [scripts/maintenance/generate_handoff_recovery_contract.py](../../../../scripts/maintenance/generate_handoff_recovery_contract.py)
- [scripts/checks/check_handoff_recovery_contract.py](../../../../scripts/checks/check_handoff_recovery_contract.py)
- [scripts/run/policy/change_flags.py](../../../../scripts/run/policy/change_flags.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [tests/unit/scripts/test_generate_handoff_recovery_contract.py](../../../../tests/unit/scripts/test_generate_handoff_recovery_contract.py)
- [tests/unit/scripts/test_check_handoff_recovery_contract.py](../../../../tests/unit/scripts/test_check_handoff_recovery_contract.py)
- `tests/unit/scripts/test_run_policy.py`

---

## Spec Delta

`run_policy` now includes:

1. `Generate handoff recovery contract`
1. `Check handoff recovery contract`

Both are scoped by `handoff/scripts` change flags in changed-only mode.

---

## Risks

1. New gate can fail if handoff corpus shape drifts without contract refresh.
1. CLI inventory/completions must stay in sync when adding new CLI modules.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_generate_handoff_recovery_contract.py --no-cov`
1. `python -m pytest tests/unit/scripts/test_check_handoff_recovery_contract.py --no-cov`
1. `python -m pytest tests/unit/scripts/test_run_policy.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Remove the new scripts.
1. Remove corresponding `run_policy` steps and `handoff` change flag.
1. Regenerate CLI inventory/completions to restore baseline.

---

## Migration Notes

No data migration required. Existing handoff corpus under `var/reports/codex_session_handoffs`
remains source-of-truth input.

---

## Evidence

- [var/artifacts/handoffs/recovery_contract.json](../../../../var/artifacts/handoffs/recovery_contract.json)
