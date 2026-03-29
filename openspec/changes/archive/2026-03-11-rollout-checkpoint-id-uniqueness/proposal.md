---
id: CHG-20260311-rollout-checkpoint-id-uniqueness
status: in_review
owner: architecture-committee
date: 2026-03-11
summary: Prevent stage checkpoint and handoff overwrite by making default checkpoint ids stage-aware.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md
ssot_refs:

  - docs/ssot/planning/02/12-cutover-stage-orchestration-protocol.md
  - docs/ssot/planning/02/15-operational-closeout-pilot-checklist-and-dry-run.md
---

# Rollout Checkpoint ID Uniqueness

---

## Summary

Make default checkpoint and handoff artifact ids stage-aware so multi-stage capture in the same
second cannot overwrite earlier artifacts.

---

## Why

`run_cutover_stage_rollout --capture-checkpoints` can trigger multiple capture calls within one
timestamp second. Timestamp-only filenames caused artifact overwrite and degraded cross-dialog
recovery fidelity.

---

## Impacted Modules

- [scripts/ops/capture_rollout_checkpoint.py](../../../../scripts/ops/capture_rollout_checkpoint.py)
- [tests/unit/scripts/test_capture_rollout_checkpoint.py](../../../../tests/unit/scripts/test_capture_rollout_checkpoint.py)

---

## Spec Delta

- Default checkpoint id now appends normalized stage token (`<utc-id>-<stage-token>`).
- Stage token normalization ensures filename safety and stable recoverability.
- Existing explicit `--checkpoint-id` override behavior remains supported.

---

## Risks

- Any downstream parser that assumed timestamp-only id format could break.

Mitigation:

- Keep timestamp prefix unchanged.
- Keep override path unchanged.
- Update tests and verify rollout command integration.

---

## Validation

- `python -m ruff check scripts/ops/capture_rollout_checkpoint.py tests/unit/scripts/test_capture_rollout_checkpoint.py`
- `pytest -q --no-cov tests/unit/scripts/test_capture_rollout_checkpoint.py`
- `python -m scripts.maintenance.run_cutover_stage_rollout --fast --capture-checkpoints --env-file .config/env/tools/.env.tools.local`

---

## Rollback

- Revert this change note and checkpoint id generation patch in one commit.
- Resume previous checkpoint capture behavior only if consumer compatibility requires it.

---

## Migration Notes

- No compatibility shim introduced.
- Artifact naming is now more explicit and collision-resistant.

---

## Evidence

- [var/artifacts/autonomy/cutover_stage_rollout_report.json](../../../../var/artifacts/autonomy/cutover_stage_rollout_report.json)
- `var/evidence/rollout/checkpoints/*.json`
- `var/evidence/rollout/handoffs/*.md`
