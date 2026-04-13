# Proposal: Govern output surfaces

______________________________________________________________________

## Why

The repository already had multiple human-facing and agent-facing output paths, but they did not
share one explicit report contract. Multi-line CLI, MCP, doctor, agent, and check-script reports
could drift in structure, metadata, and presentation, which made terminal output harder to scan and
made agent-safe parsing depend on callsite-specific conventions.

This change formalizes one governed report surface for those multi-line outputs. The goal is not to
restyle everything. The goal is to keep human terminal text readable and stable while making the
same report structure available to agent and JSON consumers without duplicate rendering logic.

______________________________________________________________________

## What Changes

In scope:

- define one canonical report payload with title, optional summary, and ordered section content
- route governed multi-line report surfaces through shared rendering and transport helpers
- attach additive structured metadata at `emit_report(...)` transport points without changing human
  report text
- align representative check-script regression tests with the additive `report_*` metadata contract
  so proof lanes assert required fields instead of exact legacy kwargs subsets and keep targeting
  current execution contracts instead of removed private helper aliases
- extend proof coverage for representative check, MCP, resource, doctor, and agent report surfaces

Out of scope:

- redesign one-line status messages or generic log lines that are not governed reports
- introduce a new external logging backend or schema versioning layer
- change command semantics, validation logic, or repository policy ownership outside output surfaces

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `output-governance`: change=governed multi-line reports MUST reuse one canonical section payload
  and additive transport metadata while preserving human terminal text; facet:lifecycle=runtime,validation;
  facet:surface=cli,mcp; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/cli/presentation.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/cli/output.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/cli/check_reporting.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py`
  - `packages/di-effect-cli/src/di_effect_cli/resources/commands.py`
  - `scripts/checks/check_dependency_floor.py`
  - `tests/unit/di_effect_tooling/test_output.py`
  - `tests/unit/di_effect_tooling/test_mcp_cli.py`
  - `tests/unit/scripts/test_check_active_doc_spec_links.py`
  - `tests/unit/scripts/test_check_active_legacy_terms.py`
  - `tests/unit/scripts/test_check_adr_code_links.py`
  - `tests/unit/scripts/test_check_adr_metadata.py`
  - `tests/unit/scripts/test_check_agent_backend_contract.py`
  - `tests/unit/scripts/test_check_artifact_path_defaults.py`
  - `tests/unit/scripts/test_check_branch_promotion_policy.py`
  - `tests/unit/scripts/test_check_ci_template_consistency.py`
  - `tests/unit/scripts/test_check_cli_config.py`
  - `tests/unit/scripts/test_check_cli_framework.py`
  - `tests/unit/scripts/test_check_commit_messages.py`
  - `tests/unit/scripts/test_check_agentic_toolchain_runtime.py`
  - `tests/unit/scripts/test_check_compat_public_api.py`
  - `tests/unit/scripts/test_check_cross_platform_compat.py`
  - `tests/unit/scripts/test_check_diff_coverage.py`
  - `tests/unit/scripts/test_check_doc_anchors.py`
  - `tests/unit/scripts/test_check_doc_depth.py`
  - `tests/unit/scripts/test_check_doc_filename_casing.py`
  - `tests/unit/scripts/test_check_doc_freshness_outputs.py`
  - `tests/unit/scripts/test_check_doc_heading_numbering.py`
  - `tests/unit/scripts/test_check_doc_imports.py`
  - `tests/unit/scripts/test_check_doc_modules.py`
  - `tests/unit/scripts/test_check_doc_naming.py`
  - `tests/unit/scripts/test_check_doc_native_markdown.py`
  - `tests/unit/scripts/test_check_doc_path_guidance.py`
  - `tests/unit/scripts/test_check_doc_redirect_mapping_duplication.py`
  - `tests/unit/scripts/test_check_doc_registry_completeness.py`
  - `tests/unit/scripts/test_check_doc_sidecars.py`
  - `tests/unit/scripts/test_check_guidelines_links.py`
  - `tests/unit/scripts/test_check_execution_boundary.py`
  - `tests/unit/scripts/test_check_ini_syntax.py`
  - `tests/unit/scripts/test_check_legacy_selector_residue.py`
  - `tests/unit/scripts/test_check_lock_platform_markers.py`
  - `tests/unit/scripts/test_check_markdown_format.py`
  - `tests/unit/scripts/test_check_markdown_format_idempotence.py`
  - `tests/unit/scripts/test_check_markdown_line_breaks.py`
  - `tests/unit/scripts/test_check_markdown_math_formulas.py`
  - `tests/unit/scripts/test_check_markdown_structure.py`
  - `tests/unit/scripts/test_check_mermaid_label_len.py`
  - `tests/unit/scripts/test_check_pyproject_layout.py`
  - `tests/unit/scripts/test_check_public_import_contracts.py`
  - `tests/unit/scripts/test_check_no_backup_artifacts.py`
  - `tests/unit/scripts/test_check_noncanonical_artifact_paths.py`
  - `tests/unit/scripts/test_check_opaque_stage_markers.py`
  - `tests/unit/scripts/test_check_require_callable.py`
  - `tests/unit/scripts/test_check_section_governance_outputs.py`
  - `tests/unit/scripts/test_check_mcp_service_invocations.py`
  - `tests/unit/scripts/test_check_test_layout.py`
  - `tests/unit/scripts/test_check_tools_state.py`
  - `tests/unit/scripts/test_check_var_layout.py`
  - `tests/unit/scripts/test_check_visibility_paths.py`

- Interfaces, migrations, or operational risks:

  - JSON consumers receive additive `report_*` metadata for governed report surfaces.
  - Human multi-line report text is expected to remain stable; any presentation drift is a
    regression.
  - The taxonomy gains one new capability so future report-surface changes have a stable owner.
