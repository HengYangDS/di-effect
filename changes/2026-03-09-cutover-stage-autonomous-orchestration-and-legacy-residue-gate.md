---
id: CHG-20260309-p0-p7-autonomous-orchestration-and-legacy-residue-gate
status: draft
owner: architecture-committee
date: 2026-03-09
summary: Add unattended P0-P7 orchestration runner, enforce tracked backup residue gate, and remove legacy backup artifact.
links:
  spec: specs/0008-provider-boundary-and-control-plane-lock.md
  decision: decisions/0007-provider-boundary-and-single-master-enforcement.md
ssot_refs:
  - docs/ssot/planning/02/06_UNATTENDED_EXECUTION_FULL_ROADMAP.md
  - docs/ssot/planning/02/10_P0_P7_AUTONOMOUS_ORCHESTRATION_PROTOCOL.md
---

# P0-P7 Autonomous Orchestration And Legacy Residue Gate

---

## Summary

Introduce `run_p0_p7_rollout` as the unattended execution entrypoint for phases P0 through P7.
Add a dedicated policy gate that fails on tracked backup/residual artifacts and remove the tracked
`changes.py.bak_before_patch` legacy file.

---

## Why

- Phase closure needed one deterministic command path with checkpoint artifacts.
- No-legacy guarantees require explicit enforcement against tracked backup residue.
- Existing roadmap docs required a concrete executable protocol, not only phase descriptions.

---

## Impacted Modules

- `scripts/maintenance/run_p0_p7_rollout.py`
- `scripts/checks/check_no_backup_artifacts.py`
- `scripts/run/run_policy.py`
- `tests/unit/scripts/test_run_p0_p7_rollout.py`
- `tests/unit/scripts/test_check_no_backup_artifacts.py`
- `tests/unit/scripts/test_run_policy.py`
- `docs/ssot/planning/02/01_ENTERPRISE_AGENTIC_PLATFORM_CUTOVER_PLAYBOOK.md`
- `docs/ssot/planning/02/06_UNATTENDED_EXECUTION_FULL_ROADMAP.md`
- `docs/ssot/planning/02/10_P0_P7_AUTONOMOUS_ORCHESTRATION_PROTOCOL.md`

---

## Spec Delta

- Add unattended P0-P7 rollout command with phase-status reporting.
- Add per-phase checkpoint/handoff emission contract.
- Add policy gate for tracked backup/residual artifacts.
- Remove tracked legacy backup artifact from policy module tree.
- Make P4 DocOS check warn-only in `--fast` mode for unattended operational runs.
- Make P6 legacy marker check changed-only in `--fast` mode and full-scope in strict mode.
- Use policy inventory snapshot in P7 fast lane to avoid blocking closeout on unrelated strict
  policy drift.

---

## Risks

- Strict backup-residue gate can block branches carrying ad hoc temporary backups.
- P0-P7 runner aggregates many gates; failures can surface earlier than previous ad hoc order.

---

## Validation

- `pytest --no-cov -q tests/unit/scripts/test_check_no_backup_artifacts.py`
- `pytest --no-cov -q tests/unit/scripts/test_run_p0_p7_rollout.py`
- `pytest --no-cov -q tests/unit/scripts/test_run_policy.py`
- `python scripts/checks/check_no_backup_artifacts.py`
- `python -m scripts.run.run_policy --list --json`
- `python -m scripts.run.run_doc_checks_fast`

---

## Rollback

- Revert this change set as one unit.
- Remove the backup-residue step from `run_policy`.
- Restore the previous ad hoc rollout command usage.

---

## Migration Notes

- Replace manual phase command chaining with:
  `python -m scripts.maintenance.run_p0_p7_rollout --fast`
- Do not commit `*.bak`, `*.orig`, `*.rej`, `*~`, or tracked `__pycache__` paths.

---

## Evidence

- Local unit test outputs and policy/docs gate outputs.
- P0-P7 rollout report and checkpoint artifacts under `var/`.
