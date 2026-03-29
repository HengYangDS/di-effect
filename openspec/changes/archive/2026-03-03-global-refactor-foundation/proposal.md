---
id: CHG-20260303-global-refactor-foundation
status: accepted
owner: unassigned
date: 2026-03-03
summary: Add a timed, output-capturing subprocess helper to the tooling package.
links:
  spec: openspec/specs/README.md#architecture-oriented
  decision:
ssot_refs: []
---

# Tooling: global refactor foundation (timed command runner)

---

## Summary

- Add a timed, output-capturing subprocess helper to the tooling package.
- Refactor CLI smoke checks to use the shared helper.
- Add shared workflow step execution primitives (serial + partitioned parallel).
- Refactor policy/tests/docs runners to use shared step execution primitives.
- Add unit tests for the new helper.
- Add a workflow evidence execution adapter to remove repeated command lambdas.
- Add shared Python module-availability helpers and reuse them in pydoclint/docformatter runners.
- Refactor additional runners (bandit/import-linter/mermaid/pip-audit/pydeps/pyreverse)
  to shared labeled command execution.

- Refactor more runners (benchmarks/ide-apply/changed-tests/mutation-tests/docstr-coverage)
  to shared labeled execution paths.

- Add shared changed-markdown target collection helper and reuse it in markdown-format and Vale runners.
- Reuse the shared timed command primitive in mypy and matrix Python probe flows.
- Refactor matrix runner probe/logging flows into shared local helpers to remove repeated
  stdout/log/evidence branches.

- Relax module-layout private-docstring "Notes/Raises" requirement to avoid lint-driven redundant content.
- Remove redundant "Notes: Private helper." blocks from pyproject layout formatter docstrings.
- Record the repo-wide refactor design plan as an OpenSPEC.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-tooling/](../../../../packages/di-effect-tooling)
- [scripts/](../../../../scripts)
- [tests/](../../../../tests)
- [openspec/specs/](../../../specs)
- [openspec/changes/](../..)

---

## Spec Delta

- [OpenSpec architecture-oriented spec group](../../../specs/README.md#architecture-oriented)

---

## Risks

Low. Change is additive in tooling; the only behavioral change is CLI smoke output normalization
(`.strip()`), which should not affect pass/fail semantics.

---

## Validation

- python -m scripts.checks.check_spec_deltas
- python -m pytest tests/unit/di_effect_tooling/test_process_commands.py
- python -m pytest tests/unit/di_effect_tooling/test_workflow_steps.py
- python -m pytest tests/unit/di_effect_tooling/test_workflow_evidence.py
- python -m pytest tests/unit/di_effect_tooling/test_process_modules.py
- python -m pytest tests/unit/di_effect_tooling/test_docs_changed.py
- python -m pytest -q -o addopts= tests/unit/scripts/test_run_matrix_tests_logging.py
- python -m pytest tests/unit/scripts/test_module_layout_docstrings.py
- python -m scripts.run.run_mypy --help
- python -m scripts.run.run_matrix_tests --help
- python -m scripts.run.run_policy --mode fast

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
