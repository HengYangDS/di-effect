# Fast Doc Checks Parallelism

## Date

2026-02-24

---

## Summary

- Add `--jobs` to control parallel command workers in `run_doc_checks_fast`.
- Extend fast doc checks to include markdown line-break, format, and structure checks.
- Keep mermaid/doc link checks path-scoped while parallelizing secondary tasks.

---

## Impacted Modules

- `scripts/run/run_doc_checks_fast.py`

---

## Spec Delta

- None.

---

## Risks

- Low: fast doc checks do slightly more work; parallel execution may increase local CPU use.

---

## Validation

- `python -m pre_commit run --all-files`
- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`

---

## Migration Notes

- Use `--jobs` to tune parallelism for `scripts.run.run_doc_checks_fast` if needed.
