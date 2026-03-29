---
id: CHG-20260309-cutover-stage-autonomous-orchestration-and-legacy-residue-gate
status: draft
owner: architecture-committee
date: 2026-03-09
summary: Add unattended cutover-stage orchestration runner, enforce tracked backup residue gate, and remove legacy backup artifacts.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md
ssot_refs:

  - docs/ssot/planning/02/06-unattended-execution-full-roadmap.md
  - docs/ssot/planning/02/12-cutover-stage-orchestration-protocol.md
---

# Cutover-Stage Autonomous Orchestration and Legacy Residue Gate

---

## Summary

Introduce `run_cutover_stage_rollout` as the unattended execution entrypoint for semantic cutover
stages. Add a dedicated policy gate that fails on tracked backup/residual artifacts and remove the
tracked `changes.py.bak_before_patch` legacy file.

---

## Why

- Stage closure needed one deterministic command path with checkpoint artifacts.
- No-legacy guarantees require explicit enforcement against tracked backup residue.
- Existing roadmap docs required a concrete executable protocol, not only stage descriptions.

---

## Impacted Modules

- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
- [scripts/checks/check_no_backup_artifacts.py](../../../../scripts/checks/check_no_backup_artifacts.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [tests/unit/scripts/test_run_cutover_stage_rollout.py](../../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)
- [tests/unit/scripts/test_check_no_backup_artifacts.py](../../../../tests/unit/scripts/test_check_no_backup_artifacts.py)
- `tests/unit/scripts/test_run_policy.py`
- `docs/ssot/planning/02/01-enterprise-agentic-platform-cutover-playbook.md`
- `docs/ssot/planning/02/06-unattended-execution-full-roadmap.md`
- `docs/ssot/planning/02/12-cutover-stage-orchestration-protocol.md`

---

## Spec Delta

- Add unattended cutover-stage rollout command with stage-status reporting.
- Add per-stage checkpoint/handoff emission contract.
- Add policy gate for tracked backup/residual artifacts.
- Remove tracked legacy backup artifact from policy module tree.
- Make `docs_governance` DocOS check warn-only in `--fast` mode for unattended operational runs.
- Make `legacy_erasure` legacy marker check changed-only in `--fast` mode and full-scope in strict
  mode.

- Use policy inventory snapshot in `operational_closeout` fast lane to avoid blocking closeout on
  unrelated strict policy drift.

---

## Risks

- Strict backup-residue gate can block branches carrying ad hoc temporary backups.
- Consolidated stage runner can surface failures earlier than previous ad hoc command chains.

---

## Validation

- `pytest --no-cov -q tests/unit/scripts/test_check_no_backup_artifacts.py`
- `pytest --no-cov -q tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `pytest --no-cov -q tests/unit/scripts/test_run_policy.py`
- `python scripts/checks/check_no_backup_artifacts.py`
- `python -m scripts.run.run_policy --list --json`
- `python -m scripts.run.run_doc_checks_fast`

---

## Rollback

- Revert this change set as one unit.
- Remove the backup-residue step from `run_policy`.
- Restore previous ad hoc rollout command usage.

---

## Migration Notes

- Replace manual command chaining with:
  `python -m scripts.maintenance.run_cutover_stage_rollout --fast`

- Do not commit `*.bak`, `*.orig`, `*.rej`, `*~`, or tracked `__pycache__` paths.

---

## Evidence

- Local unit test outputs and policy/docs gate outputs.
- Cutover-stage rollout report and checkpoint artifacts under `var/`.
