---
id: CHG-20260307-path-resolution-substrate-refactor
status: accepted
owner: unassigned
date: 2026-03-07
summary: Added shared repo path resolution substrate under `di_effect_tooling.repo.paths.resolution`.
links:
  spec:
  decision:
ssot_refs: []
---

# Path Resolution Substrate Refactor

---

## Summary

- Added shared repo path resolution substrate under `di_effect_tooling.repo.paths.resolution`.
- Rewired script path helpers in `scripts/generate`, `scripts/maintenance`, and `scripts/run` to
  delegate to the shared substrate instead of duplicating local `_resolve_path` logic.

- Rewired optional path resolution call sites to use shared `resolve_optional_repo_path`.
- Aligned DocOS control-plane `resolve_repo_path` helper with the shared substrate.
- Removed local fallback cache shim in `scripts/run/run_matrix_tests.py` and now directly reuses
  `di_effect_compat.cache`.

- Added executable governance checks to block regressions:

  - `check_path_resolution_wrappers.py` prevents reintroduction of passthrough resolver wrappers.
  - `check_script_private_access.py` enforces script private-symbol access allowlist discipline.

- Harmonized governance mapping artifact generation and check normalization so `--check` stays
  consistent with mdformat-normalized markdown outputs.

- Completed Wave Q private-access convergence in `scripts` by replacing private symbol imports with
  public module APIs and leaving compatibility bridges only at prior paths.

- Integrated Temporal runtime governance into `run_policy` and tightened host-residue cleanup for
  wildcard startup script paths.

- Added unit tests for the new shared path resolution substrate.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/repo/paths/resolution.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/paths/resolution.py)
- [packages/di-effect-tooling/src/di_effect_tooling/docs/control_plane.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/docs/control_plane.py)
- [scripts/checks/check_superseded_adr_refs.py](../../../../scripts/checks/check_superseded_adr_refs.py)
- [scripts/generate/generate_completions.py](../../../../scripts/generate/generate_completions.py)
- [scripts/generate/generate_resource_registry.py](../../../../scripts/generate/generate_resource_registry.py)
- [scripts/generate/resource_tool.py](../../../../scripts/generate/resource_tool.py)
- [scripts/generate/generate_governance_mapping.py](../../../../scripts/generate/generate_governance_mapping.py)
- [scripts/checks/check_cli_completions.py](../../../../scripts/checks/check_cli_completions.py)
- [scripts/maintenance/assess_temporal_migration.py](../../../../scripts/maintenance/assess_temporal_migration.py)
- [scripts/maintenance/auto_optimize_docs.py](../../../../scripts/maintenance/auto_optimize_docs.py)
- [scripts/maintenance/audit_process_lifecycle.py](../../../../scripts/maintenance/audit_process_lifecycle.py)
- [scripts/maintenance/autonomy_service_registry.py](../../../../scripts/maintenance/autonomy_service_registry.py)
- [scripts/maintenance/build_repo_graph_index.py](../../../../scripts/maintenance/build_repo_graph_index.py)
- [scripts/maintenance/cleanup_host_runtime_residue.py](../../../../scripts/maintenance/cleanup_host_runtime_residue.py)
- [scripts/maintenance/format_migration_audit.py](../../../../scripts/maintenance/format_migration_audit.py)
- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
- [scripts/maintenance/generate_abstraction_recommendations.py](../../../../scripts/maintenance/generate_abstraction_recommendations.py)
- [scripts/maintenance/ingest_external_knowledge.py](../../../../scripts/maintenance/ingest_external_knowledge.py)
- `scripts/maintenance/install_local_scheduler_startup.py`
- [scripts/maintenance/maintain_autonomy_memory.py](../../../../scripts/maintenance/maintain_autonomy_memory.py)
- [scripts/maintenance/manage_autonomy_runtime.py](../../../../scripts/maintenance/manage_autonomy_runtime.py)
- [scripts/maintenance/manage_autonomy_service.py](../../../../scripts/maintenance/manage_autonomy_service.py)
- [scripts/maintenance/opportunity_engine.py](../../../../scripts/maintenance/opportunity_engine.py)
- [scripts/maintenance/refactor_ssot_signals.py](../../../../scripts/maintenance/refactor_ssot_signals.py)
- [scripts/maintenance/refactor_structural_signals.py](../../../../scripts/maintenance/refactor_structural_signals.py)
- [scripts/maintenance/\_refactor_ssot_signals.py](../../../../scripts/maintenance/_refactor_ssot_signals.py)
- [scripts/maintenance/\_refactor_structural_signals.py](../../../../scripts/maintenance/_refactor_structural_signals.py)
- `scripts/maintenance/manage_local_scheduler.py`
- [scripts/maintenance/manage_temporal_runtime.py](../../../../scripts/maintenance/manage_temporal_runtime.py)
- [scripts/maintenance/manage_temporal_runtime.py](../../../../scripts/maintenance/manage_temporal_runtime.py)
- `scripts/maintenance/plan_ty_debt_waves.py`
- [scripts/maintenance/run_diff_validation.py](../../../../scripts/maintenance/run_diff_validation.py)
- `scripts/maintenance/run_local_scheduler.py`
- [scripts/maintenance/run_autonomy_full_rollout.py](../../../../scripts/maintenance/run_autonomy_full_rollout.py)
- [scripts/maintenance/run_autonomy_foundation_rollout.py](../../../../scripts/maintenance/run_autonomy_foundation_rollout.py)
- [scripts/maintenance/run_single_agent_orchestrator.py](../../../../scripts/maintenance/run_single_agent_orchestrator.py)
- [scripts/maintenance/run_temporal_worker.py](../../../../scripts/maintenance/run_temporal_worker.py)
- [scripts/run/run_ci_emulators.py](../../../../scripts/run/run_ci_emulators.py)
- [scripts/run/doc_checks_plan.py](../../../../scripts/run/doc_checks_plan.py)
- [scripts/run/run_matrix_tests.py](../../../../scripts/run/run_matrix_tests.py)
- [scripts/run/run_doc_checks.py](../../../../scripts/run/run_doc_checks.py)
- [scripts/run/run_doc_checks_fast.py](../../../../scripts/run/run_doc_checks_fast.py)
- [scripts/run/run_mypy.py](../../../../scripts/run/run_mypy.py)
- [scripts/run/run_tox_docker_matrix.py](../../../../scripts/run/run_tox_docker_matrix.py)
- [scripts/checks/check_path_resolution_wrappers.py](../../../../scripts/checks/check_path_resolution_wrappers.py)
- [scripts/checks/check_script_private_access.py](../../../../scripts/checks/check_script_private_access.py)
- [scripts/\_internal/doc_checks.py](../../../../scripts/_internal/doc_checks.py)
- [scripts/\_internal/opportunity_engine.py](../../../../scripts/_internal/opportunity_engine.py)
- [.config/tooling/repo/path_resolution_wrappers.toml](../../../../.config/tooling/repo/path_resolution_wrappers.toml)
- [.config/tooling/repo/script_private_access.toml](../../../../.config/tooling/repo/script_private_access.toml)
- [.config/tooling/repo/config_layout.toml](../../../../.config/tooling/repo/config_layout.toml)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/path_resolution_wrappers_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/path_resolution_wrappers_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/script_private_access_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/script_private_access_policy.py)
- [tests/unit/di_effect_tooling/test_repo_paths_resolution.py](../../../../tests/unit/di_effect_tooling/test_repo_paths_resolution.py)
- [tests/unit/scripts/test_check_path_resolution_wrappers.py](../../../../tests/unit/scripts/test_check_path_resolution_wrappers.py)
- [tests/unit/scripts/test_check_script_private_access.py](../../../../tests/unit/scripts/test_check_script_private_access.py)
- [tests/unit/scripts/test_check_temporal_runtime_governance.py](../../../../tests/unit/scripts/test_check_temporal_runtime_governance.py)

---

## Spec Delta

- Script orchestration layers now consume a single path-resolution substrate to reduce duplicate
  imperative logic and keep behavior consistent across maintenance/generation/runtime entrypoints.

- Compat/cache policy is applied directly in matrix test runner, removing local fallback behavior.
- Policy gates now codify two script-governance baselines:

  - no redundant passthrough resolver wrappers;
  - no unapproved cross-module private symbol access in scripts.

- Governance mapping markdown checks normalize thematic-break variants so generated/report artifacts
  remain stable under mdformat.

- Script private-access allowlist is now empty; prior private module paths remain only as
  compatibility bridge modules while active call sites consume public APIs.

---

## Risks

- None.

---

## Validation

- `python -m py_compile $(git diff --name-only -- '*.py')`
- `python -m pytest --no-cov` for:

  - `test_generate_completions::test_render_completion_executes_shell_complete_under_lock`
  - `test_run_mypy::test_run_mypy_includes_python_version_flag`

- `python -m pytest --no-cov -q` for impacted script test modules (maintenance/generate/run suite).
- `python -m pytest -q -o addopts=""` for:

  - [tests/unit/scripts/test_check_path_resolution_wrappers.py](../../../../tests/unit/scripts/test_check_path_resolution_wrappers.py)
  - [tests/unit/scripts/test_check_script_private_access.py](../../../../tests/unit/scripts/test_check_script_private_access.py)
  - [tests/unit/scripts/test_check_temporal_runtime_governance.py](../../../../tests/unit/scripts/test_check_temporal_runtime_governance.py)
  - [tests/unit/di_effect_cli/test_run_policy.py](../../../../tests/unit/di_effect_cli/test_run_policy.py)

- `python -m pytest -q -o addopts=""` for:

  - [tests/unit/scripts/test_doc_checks_mermaid_command.py](../../../../tests/unit/scripts/test_doc_checks_mermaid_command.py)
  - [tests/unit/scripts/test_opportunity_engine.py](../../../../tests/unit/scripts/test_opportunity_engine.py)
  - [tests/unit/scripts/test_run_doc_checks_fast.py](../../../../tests/unit/scripts/test_run_doc_checks_fast.py)
  - [tests/unit/scripts/test_harden_collaboration.py](../../../../tests/unit/scripts/test_harden_collaboration.py)

- `python -m ruff format` over touched maintenance/run scripts and temporal-runtime tests.
- `python -m scripts.run.run_policy --mode full`
- `python scripts/generate/generate_governance_mapping.py --check`
- `python -m scripts.run.run_markdown_format --include-ssot`
  `docs/ssot/guides/reference/temporal-migration-playbook.md scripts/README.md`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
