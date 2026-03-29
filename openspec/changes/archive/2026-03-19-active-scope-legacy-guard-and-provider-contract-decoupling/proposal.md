---
id: CHG-20260319-active-scope-legacy-guard-and-provider-contract-decoupling
status: accepted
owner: unassigned
date: 2026-03-19
summary: Decouple provider-contract core requirement from decp2 and add active-scope legacy-term gate.
links:
  spec:
  decision:
ssot_refs: []
---

# active-scope guard and provider-contract decoupling

---

## Summary

- Update `check_work_tracking_provider_contract` to require only primary tracker providers (`gitlab`, `youtrack`) and validate extra non-master providers generically.
- Add `check_active_legacy_terms` to block `legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter` in active control-plane scope unless explicitly marked as historical/legacy context.
- Wire the new check into `run_cutover_stage_rollout` under `legacy_erasure`.
- Add/refresh unit tests for the provider contract, new gate, and rollout command matrix.

---

## Why

- Remove hidden coupling that treated one historical provider as mandatory contract truth.
- Enforce P6 anti-residue policy with executable gates rather than manual grep-only discipline.

---

## Validation

- `python -m ruff check scripts/checks/check_work_tracking_provider_contract.py scripts/checks/check_active_legacy_terms.py scripts/maintenance/run_cutover_stage_rollout.py tests/unit/scripts/test_check_work_tracking_provider_contract.py tests/unit/scripts/test_check_active_legacy_terms.py tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `python -m pytest -q --no-cov tests/unit/scripts/test_check_work_tracking_provider_contract.py tests/unit/scripts/test_check_active_legacy_terms.py tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `python -m scripts.run.run_doc_checks_fast`

---

## Impacted Modules

- [scripts/checks/check_work_tracking_provider_contract.py](../../../../scripts/checks/check_work_tracking_provider_contract.py)
- [scripts/checks/check_active_legacy_terms.py](../../../../scripts/checks/check_active_legacy_terms.py)
- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
- [tests/unit/scripts/test_check_work_tracking_provider_contract.py](../../../../tests/unit/scripts/test_check_work_tracking_provider_contract.py)
- [tests/unit/scripts/test_check_active_legacy_terms.py](../../../../tests/unit/scripts/test_check_active_legacy_terms.py)
- [tests/unit/scripts/test_run_cutover_stage_rollout.py](../../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md
- docs/local-first-decoupling-blueprint/bp-013-active-scope-guard-and-provider-contract-decoupling.md
- docs/local-first-decoupling-blueprint/README.md

---

## Spec Delta

- None (policy/check hardening and documentation alignment only).

---

## Risks

- Low: active-scope term check may require context-token tuning as cleanup windows narrow.
- Low: provider-contract behavior now depends on allowed-provider composition; tests cover core branches.

---

## Rollback

- Revert this change set, or remove `active-scope legacy term gate` from rollout stage list.

---

## Migration Notes

- No runtime behavior changes unless `run_cutover_stage_rollout` reaches `legacy_erasure`.
- Existing historical docs remain valid; active-scope gate only blocks unqualified legacy brand reintroduction.

---

## Evidence

- [tests/unit/scripts/test_check_work_tracking_provider_contract.py](../../../../tests/unit/scripts/test_check_work_tracking_provider_contract.py)
- [tests/unit/scripts/test_check_active_legacy_terms.py](../../../../tests/unit/scripts/test_check_active_legacy_terms.py)
- [tests/unit/scripts/test_run_cutover_stage_rollout.py](../../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)
