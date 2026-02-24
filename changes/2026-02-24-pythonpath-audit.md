# Pythonpath Audit for Run Scripts

## Date

2026-02-24

---

## Summary

- Ensure repo PYTHONPATH is applied when run scripts spawn Python subprocesses.
- Align daily snapshots, architecture graphs, and fast doc checks with the shared env setup.

---

## Impacted Modules

- `scripts/run/run_architecture_graphs.py`
- `scripts/run/run_daily_snapshots.py`
- `scripts/run/run_doc_checks_fast.py`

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

## Migration Notes

- None.
