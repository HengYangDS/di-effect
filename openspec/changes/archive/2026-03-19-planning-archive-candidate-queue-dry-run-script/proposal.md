---
id: CHG-20260319-planning-archive-candidate-queue-dry-run-script
status: accepted
owner: unassigned
date: 2026-03-19
summary: Add executable dry-run script and tests for planning/02 archive-candidate queue.
links:
  spec:
  decision:
ssot_refs: []
---

# planning/02 archive queue dry-run script

---

## Summary

- Add script: `scripts/run/run_planning_archive_candidate_queue_dry_run.py`.
- Validate queue playbook, planning/02 index mapping, and topic metadata markers.
- Optionally run doc/policy gates and emit JSON report under `var/artifacts/docs/`.
- Add tests: `tests/unit/scripts/test_run_planning_archive_candidate_queue_dry_run.py`.
- Update queue playbook command examples to include this script.

---

## Why

- Convert archive-candidate governance into repeatable machine-checkable precheck/validate steps.
- Reduce manual drift between queue playbook, planning index mapping, and topic metadata.

---

## Validation

- `pytest -q --no-cov tests/unit/scripts/test_run_planning_archive_candidate_queue_dry_run.py`
- `python -m scripts.run.run_planning_archive_candidate_queue_dry_run --no-run-gates`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [scripts/run/run_planning_archive_candidate_queue_dry_run.py](../../../../scripts/run/run_planning_archive_candidate_queue_dry_run.py)
- [tests/unit/scripts/test_run_planning_archive_candidate_queue_dry_run.py](../../../../tests/unit/scripts/test_run_planning_archive_candidate_queue_dry_run.py)
- docs/local-first-decoupling-blueprint/bp-015-p6-legacy-archive-candidate-queue.md

---

## Spec Delta

- None (automation and documentation governance only).

---

## Risks

- Low: token-based checks are intentionally strict and may require updates when headings are renamed.

---

## Rollback

- Revert this change set; queue process falls back to manual checklist.

---

## Migration Notes

- Keep token checks aligned with the queue playbook and planning/02 mapping table.

---

## Evidence

- [scripts/run/run_planning_archive_candidate_queue_dry_run.py](../../../../scripts/run/run_planning_archive_candidate_queue_dry_run.py)
