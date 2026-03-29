---
id: CHG-20260309-cutover-stage-strict-lane-readiness-hardening
status: draft
owner: architecture-committee
date: 2026-03-09
summary: Harden strict cutover-stage rollout by fixing DocOS registry drift, reducing legacy-marker false positives, and adding env-file preloading for provider readiness gates.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md
ssot_refs:

  - docs/ssot/planning/02/12-cutover-stage-orchestration-protocol.md
---

# Cutover-Stage Strict Lane Readiness Hardening

---

## Summary

Harden strict cutover-stage execution by removing false-positive blockers and making provider gate
environment loading deterministic.

---

## Why

- Strict lanes must produce stable evidence before unattended long runs.
- Provider readiness checks need deterministic env sourcing in automation shells.
- Legacy marker checks should fail on real residue, not fixture noise.

---

## Impacted Modules

- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
- [scripts/checks/check_no_shims_or_deprecated.py](../../../../scripts/checks/check_no_shims_or_deprecated.py)
- `docs/ssot/planning/02/12-cutover-stage-orchestration-protocol.md`
- [tests/unit/scripts/test_run_cutover_stage_rollout.py](../../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)

---

## Spec Delta

- Add `--env-file` and `--no-env-file` support to the cutover-stage runner.
- Keep strict `legacy_erasure` semantics as full-scope while excluding test fixtures.
- Keep `docs_governance` DocOS lane warn-only in fast mode and strict in full mode.
- Align report output to `var/artifacts/autonomy/cutover_stage_rollout_report.json`.

---

## Risks

- Strict lane can expose pre-existing environment drift and fail earlier than previous ad hoc runs.
- Env-file preload can hide missing host env configuration if operators rely on implicit defaults.

---

## Validation

- `pytest --no-cov -q tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `python -m scripts.maintenance.run_cutover_stage_rollout --keep-going`

---

## Rollback

- Revert this change set as one unit.
- Remove env-file preload flags from the runner.
- Restore prior strict-lane command options.

---

## Migration Notes

- Replace strict rollout invocations with
  `python -m scripts.maintenance.run_cutover_stage_rollout --keep-going` during diagnostics.

- Use `--no-env-file` only when environment values are managed by the calling runtime.

---

## Evidence

- Strict lane runner report under `var/artifacts/autonomy/cutover_stage_rollout_report.json`.
- Provider readiness failure output when required GitLab env vars are absent.
