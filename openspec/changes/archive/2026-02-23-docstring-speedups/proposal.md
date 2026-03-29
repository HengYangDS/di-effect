---
id: CHG-20260223-docstring-speedups
status: accepted
owner: unassigned
date: 2026-02-23
summary: Added a pydoclint runner that targets changed Python files in pre-commit.
links:
  spec:
  decision:
ssot_refs: []
---

# Docstring Tooling And Test Speedups

---

## Summary

- Added a pydoclint runner that targets changed Python files in pre-commit.
- Added `DI_EFFECT_TEST_WORKERS` to opt into test parallelism in `run_tests`.
- Centralized Markdown path expansion for Markdown checks to keep skip roots consistent.
- Refactored the config layout check to stay within complexity limits.
- Added a policy gate for pydoclint (changed-only targeting when possible).
- Documented the docstring toolchain and environment flag.
- Synced the CLI inventory after adding a new run script.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/run/run_pydoclint.py](../../../../scripts/run/run_pydoclint.py)
- `packages/di-effect-stdlib/src/di_effect_stdlib/text/paths.py`
- [scripts/checks/check_markdown_format.py](../../../../scripts/checks/check_markdown_format.py)
- [scripts/checks/check_markdown_line_breaks.py](../../../../scripts/checks/check_markdown_line_breaks.py)
- [scripts/checks/check_markdown_structure.py](../../../../scripts/checks/check_markdown_structure.py)
- [scripts/checks/check_config_layout.py](../../../../scripts/checks/check_config_layout.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [.pre-commit-config.yaml](../../../../.pre-commit-config.yaml)
- [scripts/run/run_tests.py](../../../../scripts/run/run_tests.py)
- `docs/ssot/guides/reference/runbook-registry.md`
- [.config/lint/python/README.md](../../../../.config/lint/python/README.md)

---

## Spec Delta

- `docs/ssot/guides/reference/runbook-registry.md`

---

## Risks

- Pydoclint now runs on changed files in pre-commit; full runs remain available via RUN-101.
- `DI_EFFECT_TEST_WORKERS` may increase parallelism; keep it unset when xdist is unavailable.

---

## Validation

- Not run (not requested).

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
