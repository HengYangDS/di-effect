# Tasks: Retire proof hygiene residue

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-03-28

______________________________________________________________________

## Completed Work

______________________________________________________________________

## 1. Change Preparation

- [x] 1.1 Capture the proof-baseline hygiene scope and delta spec.

______________________________________________________________________

## 2. Implementation

- [x] 2.1 Normalize archived OpenSpec Markdown snapshots so full CI no longer rewrites BOM residue.
- [x] 2.2 Align targeted MCP helper docstrings with current pydoclint requirements.
- [x] 2.3 Resolve the local MCP lint residues reported by full CI without changing runtime behavior.

______________________________________________________________________

## 3. Verification

- [x] 3.1 Re-run targeted lint checks plus full policy/CI lanes and record the remaining baseline.

______________________________________________________________________

## 4. Remaining Baseline

- `openspec validate --changes` passes.
- `python -m scripts.run.run_policy --mode full` passes under `gate-dev`.
- `python -m scripts.run.run_ci_pipeline --mode full` now reaches the full test lane and still fails on an unrelated six-test baseline outside this change scope:
  `tests/unit/di_effect_tooling/test_execution_boundary_policy.py::test_defaults_are_loaded`,
  `tests/unit/di_effect_stdlib/test_context_logging_validation.py::test_logging_typing_import_fallback`,
  `tests/unit/scripts/test_check_internal_imports.py::test_wrapper_returns_success_when_both_canonical_checks_pass`,
  `tests/unit/scripts/test_check_internal_imports.py::test_wrapper_returns_failure_when_one_canonical_check_fails`,
  `tests/unit/scripts/test_run_diagram_design_workflow.py::test_resolve_graphviz_bin_dir_uses_programfiles_env_anchor`,
  `tests/unit/scripts/test_run_mypy.py::test_candidate_env_roots_include_windows_system_conda_locations`.
