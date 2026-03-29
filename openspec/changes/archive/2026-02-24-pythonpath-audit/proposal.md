---
id: CHG-20260224-pythonpath-audit
status: accepted
owner: unassigned
date: 2026-02-24
summary: Ensure repo PYTHONPATH is applied when run scripts spawn Python subprocesses.
links:
  spec:
  decision:
ssot_refs: []
---

# Pythonpath Audit for Run Scripts

---

## Summary

- Ensure repo PYTHONPATH is applied when run scripts spawn Python subprocesses.
- Align daily snapshots, architecture graphs, and fast doc checks with the shared env setup.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/run/run_architecture_graphs.py](../../../../scripts/run/run_architecture_graphs.py)
- [scripts/run/run_daily_snapshots.py](../../../../scripts/run/run_daily_snapshots.py)
- [scripts/run/run_doc_checks_fast.py](../../../../scripts/run/run_doc_checks_fast.py)

---

## Spec Delta

- None.

---

## Risks

- Low: environment-only changes for subprocess invocations.

---

## Validation

- `python -m scripts.run.run_doc_checks_fast docs/README.md`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
