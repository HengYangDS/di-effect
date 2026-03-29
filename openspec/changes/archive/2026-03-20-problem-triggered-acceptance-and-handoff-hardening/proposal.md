---
id: CHG-20260320-problem-triggered-acceptance-and-handoff-hardening
status: accepted
owner: unassigned
date: 2026-03-20
summary: Add a unified problem-triggered acceptance entrypoint and harden rollout checkpoint/handoff recovery content.
links:
  spec:
  decision:
ssot_refs: []
---

# Problem-triggered acceptance and handoff hardening

---

## Summary

- Add `scripts.run.run_problem_triggered_acceptance` as one trigger-based acceptance entrypoint.
- Implement three trigger bundles: `code_change`, `control_plane_risk`, `high_risk_or_regression`.
- Upgrade `scripts.ops.capture_rollout_checkpoint` handoff rendering with evidence/spec/work-item sections and recommended commands.
- Harden `scripts.maintenance.run_cutover_stage_rollout` checkpoint capture to provide stage-specific recovery commands and blocked reasons.
- Add unit tests for new trigger runner and enhanced handoff/checkpoint behaviors.

---

## Why

- Current execution still depends on manually stitching multiple commands for one incident/trigger.
- Existing handoffs are often too generic to recover quickly (missing evidence paths and executable recovery commands).
- Trigger-based execution and richer handoff payloads are required for problem-first operation without reintroducing rhythm-based goals.

---

## Validation

- `python -m pytest -q --no-cov tests/unit/scripts/test_run_problem_triggered_acceptance.py tests/unit/scripts/test_capture_rollout_checkpoint.py tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [scripts/run/run_problem_triggered_acceptance.py](../../../../scripts/run/run_problem_triggered_acceptance.py)
- [scripts/ops/capture_rollout_checkpoint.py](../../../../scripts/ops/capture_rollout_checkpoint.py)
- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
- [tests/unit/scripts/test_run_problem_triggered_acceptance.py](../../../../tests/unit/scripts/test_run_problem_triggered_acceptance.py)
- [tests/unit/scripts/test_capture_rollout_checkpoint.py](../../../../tests/unit/scripts/test_capture_rollout_checkpoint.py)
- [tests/unit/scripts/test_run_cutover_stage_rollout.py](../../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)
- docs/local-first-decoupling-blueprint/bp-021-problem-triggered-execution-and-handoff-hardening-plan.md
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md
- docs/local-first-decoupling-blueprint/README.md

---

## Spec Delta

- None (execution-path and recovery-quality hardening under existing local-first decoupling blueprint).

---

## Risks

- Medium: new trigger orchestrator can execute heavy bundles; misuse may increase command runtime.
- Medium: richer checkpoint capture introduces additional fields in handoff/checkpoint outputs (consumers should tolerate additive fields).

---

## Rollback

- Remove `run_problem_triggered_acceptance` and return to direct per-script manual execution.
- Revert checkpoint/handoff enhancements in `capture_rollout_checkpoint` and `run_cutover_stage_rollout`.

---

## Migration Notes

- Existing script entrypoints remain valid; trigger runner is additive.
- Existing checkpoint JSON consumers should treat `work_ledger.recovery_commands` as optional/additive.
- Legacy handoff files remain unchanged; enriched handoff format applies to new captures.

---

## Evidence

- `var/artifacts/autonomy/problem_triggered_acceptance/latest.json` (when run)
