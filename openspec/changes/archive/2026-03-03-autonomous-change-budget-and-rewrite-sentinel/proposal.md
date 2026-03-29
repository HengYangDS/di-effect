---
id: CHG-20260303-autonomous-change-budget-and-rewrite-sentinel
status: accepted
owner: unassigned
date: 2026-03-03
summary: Added an opportunity-engine rewrite sentinel in collaboration hardening that records per-probe drift evidence and can auto-repair known contract drift.
links:
  spec:
  decision:
ssot_refs: []
---

# Autonomous Change Budget And Rewrite Sentinel

---

## Summary

- Added an opportunity-engine rewrite sentinel in collaboration hardening that
  records per-probe drift evidence and can auto-repair known contract drift.

- Added autonomous evolve change-budget enforcement for `daily` runs (default
  `max_changed_files=30`) with CLI override.

- Updated `just autonomous-daily` to pass explicit change budget.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/harden_collaboration.py](../../../../scripts/maintenance/harden_collaboration.py)
- [scripts/maintenance/autonomous_evolve.py](../../../../scripts/maintenance/autonomous_evolve.py)
- [tests/unit/scripts/test_harden_collaboration.py](../../../../tests/unit/scripts/test_harden_collaboration.py)
- [tests/unit/scripts/test_autonomous_evolve.py](../../../../tests/unit/scripts/test_autonomous_evolve.py)
- [justfile](../../../../justfile)

---

## Spec Delta

- Collaboration hardening now includes rewrite probe evidence for opportunity
  engine targets and surfaces drift as a first-class finding.

- Autonomous evolve now enforces a configurable changed-file budget and records
  budget outcomes in summary metadata.

---

## Risks

- Rewrite probes execute extra maintenance commands and may increase
  `collab-health` runtime.

- Change budget can fail unattended runs if a routine sync exceeds the default
  threshold; threshold remains overridable via `--max-changed-files`.

---

## Validation

- `python -m pytest tests/unit/scripts/test_harden_collaboration.py -q --no-cov`
- `python -m pytest tests/unit/scripts/test_autonomous_evolve.py -q --no-cov`
- `python -m scripts.maintenance.harden_collaboration --refresh-cli-metadata --fail-on-open`
- `python -m scripts.run.run_policy --mode fast`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
