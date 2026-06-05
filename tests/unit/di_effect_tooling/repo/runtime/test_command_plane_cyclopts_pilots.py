"""Tests for Cyclopts command-plane pilot bindings."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_KIND_CYCLOPTS_APP,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)

# ============================================================================
# Tests
# ============================================================================


def test_gitlab_governance_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.branch.gitlab-governance')

    assert spec is not None
    assert spec.path == ('repo', 'branch', 'gitlab-governance')
    assert spec.module == 'di_effect_tooling.repo.branch_promotion.cli.gitlab_governance'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_commit_messages_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.branch.commit-messages')

    assert spec is not None
    assert spec.path == ('repo', 'branch', 'commit-messages')
    assert spec.module == 'di_effect_tooling.repo.branch_promotion.cli.commit_messages'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_changed_scope_paths_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.changed-scope.paths')

    assert spec is not None
    assert spec.path == ('repo', 'changed-scope', 'paths')
    assert spec.module == 'di_effect_tooling.repo.changed_scope.cli.paths'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_boundary_execution_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.boundaries.execution')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'boundaries', 'execution')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.boundaries.execution.boundary'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_boundary_execution_surface_private_access_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool(
        'repo.check.boundaries.execution-surface-private-access'
    )

    assert spec is not None
    assert spec.path == ('repo', 'check', 'boundaries', 'execution-surface-private-access')
    assert (
        spec.module
        == 'di_effect_tooling.repo.policy.checks.cli.boundaries.execution.surface_private_access'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_boundary_generic_private_slabs_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool(
        'repo.check.boundaries.generic-private-slabs'
    )

    assert spec is not None
    assert spec.path == ('repo', 'check', 'boundaries', 'generic-private-slabs')
    assert (
        spec.module == 'di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.generic_slabs'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_boundary_require_callable_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.boundaries.require-callable')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'boundaries', 'require-callable')
    assert (
        spec.module == 'di_effect_tooling.repo.policy.checks.cli.boundaries.callables.requirements'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_boundary_text_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.boundaries.text')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'boundaries', 'text')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.boundaries.content.text'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_cli_config_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.cli.config')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'cli', 'config')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.interface.config'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_cli_framework_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.cli.framework')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'cli', 'framework')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.interface.framework'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_cli_completions_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.cli.completions')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'cli', 'completions')
    assert spec.module == 'di_effect_tooling.repo.runtime.checks.cli.completions'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_cli_help_contract_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.cli.help-contract')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'cli', 'help-contract')
    assert spec.module == 'di_effect_tooling.repo.runtime.checks.cli.help_contract'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_cli_smoke_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.cli.smoke')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'cli', 'smoke')
    assert spec.module == 'di_effect_tooling.repo.runtime.checks.cli.smoke.control'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_dependency_consistency_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.dependencies.consistency')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'dependencies', 'consistency')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.dependencies.consistency'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_dependency_floor_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.dependencies.floor')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'dependencies', 'floor')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.dependencies.floor'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_dependency_lock_markers_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.dependencies.lock-markers')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'dependencies', 'lock-markers')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.dependencies.lock_markers'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_dependency_optional_extras_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.dependencies.optional-extras')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'dependencies', 'optional-extras')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.dependencies.optional.extras'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_dependency_optional_usage_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.dependencies.optional-usage')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'dependencies', 'optional-usage')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.dependencies.optional.usage'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_artifact_defaults_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.artifacts.defaults')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'artifacts', 'defaults')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.artifacts.defaults'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_artifact_backup_residue_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.artifacts.backup-residue')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'artifacts', 'backup-residue')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.artifacts.backup_residue'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_artifact_noncanonical_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.artifacts.noncanonical')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'artifacts', 'noncanonical')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.artifacts.noncanonical'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_artifact_root_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.artifacts.root')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'artifacts', 'root')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.artifacts.root'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_quality_bom_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.quality.bom')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'quality', 'bom')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.quality.bom'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_quality_diff_coverage_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.quality.diff-coverage')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'quality', 'diff-coverage')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.quality.diff_coverage'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_quality_json_rendering_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.quality.json-rendering')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'quality', 'json-rendering')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.rendering.json'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_portability_imports_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.portability.imports')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'portability', 'imports')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.imports.portability'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_layout_module_layout_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.layout.module-layout')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'layout', 'module-layout')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.layout.module_layout'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_normalize_module_layout_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.normalize.module-layout')

    assert spec is not None
    assert spec.path == ('repo', 'normalize', 'module-layout')
    assert spec.module == 'di_effect_tooling.repo.module_layout.normalization.cli'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_governance_policy_registry_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.governance.policy-registry')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'governance', 'policy-registry')
    assert (
        spec.module
        == 'di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.registry'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_governance_exception_budget_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.governance.exception-budget')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'governance', 'exception-budget')
    assert (
        spec.module == 'di_effect_tooling.repo.policy.checks.cli.governance.policy.budget.exception'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_governance_agent_harness_status_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.governance.agent-harness-status')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'governance', 'agent-harness-status')
    assert (
        spec.module
        == 'di_effect_tooling.repo.policy.checks.cli.governance.agent_harness.status_report'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_governance_principle_coverage_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.governance.principle-coverage')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'governance', 'principle-coverage')
    assert (
        spec.module
        == 'di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.principles'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP
    assert spec.app_attr == 'coverage_app'


def test_governance_principle_registry_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.governance.principle-registry')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'governance', 'principle-registry')
    assert (
        spec.module
        == 'di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.principles'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP
    assert spec.app_attr == 'registry_app'


def test_governance_public_api_registry_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.governance.public-api-registry')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'governance', 'public-api-registry')
    assert (
        spec.module
        == 'di_effect_tooling.repo.policy.checks.cli.governance.policy.public_api.registry'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_governance_ai_signature_residue_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.governance.ai-signature-residue')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'governance', 'ai-signature-residue')
    assert (
        spec.module
        == 'di_effect_tooling.repo.policy.checks.cli.governance.language.ai_signature_residue'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_governance_phase_selector_residue_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool(
        'repo.check.governance.phase-selector-residue'
    )

    assert spec is not None
    assert spec.path == ('repo', 'check', 'governance', 'phase-selector-residue')
    assert (
        spec.module
        == 'di_effect_tooling.repo.policy.checks.cli.governance.language.phase_selector_residue'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_governance_residue_boundary_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.governance.residue-boundary')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'governance', 'residue-boundary')
    assert (
        spec.module
        == 'di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.residue'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_governance_retired_terms_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.governance.retired-terms')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'governance', 'retired-terms')
    assert (
        spec.module == 'di_effect_tooling.repo.policy.checks.cli.governance.language.retired_terms'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_governance_stage_markers_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.governance.stage-markers')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'governance', 'stage-markers')
    assert (
        spec.module == 'di_effect_tooling.repo.policy.checks.cli.governance.language.stage_markers'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_governance_work_tracking_convergence_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool(
        'repo.check.governance.work-tracking-convergence'
    )

    assert spec is not None
    assert spec.path == ('repo', 'check', 'governance', 'work-tracking-convergence')
    assert (
        spec.module
        == 'di_effect_tooling.repo.policy.checks.cli.governance.language.work_tracking_convergence'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_layout_repo_root_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.layout.repo-root')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'layout', 'repo-root')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.layout.checks'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP
    assert spec.app_attr == 'repo_root_app'


def test_layout_root_pyproject_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.layout.root-pyproject')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'layout', 'root-pyproject')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.layout.checks'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP
    assert spec.app_attr == 'root_pyproject_app'


def test_layout_tests_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.layout.tests')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'layout', 'tests')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.layout.checks'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP
    assert spec.app_attr == 'tests_app'


def test_layout_var_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.layout.var')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'layout', 'var')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.layout.checks'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP
    assert spec.app_attr == 'var_app'


def test_layout_governed_python_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.layout.governed-python')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'layout', 'governed-python')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.layout.python.governed_python'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_layout_python_blank_lines_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.layout.python-blank-lines')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'layout', 'python-blank-lines')
    assert (
        spec.module == 'di_effect_tooling.repo.policy.checks.cli.layout.python.python_blank_lines'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_worktree_primary_branch_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.worktree.primary-branch')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'worktree', 'primary-branch')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.worktree.primary_branch'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_worktree_primary_mutation_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.worktree.primary-mutation')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'worktree', 'primary-mutation')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.worktree.primary_mutation'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_worktree_single_writer_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.worktree.single-writer')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'worktree', 'single-writer')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.worktree.single_writer'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_layout_package_pyproject_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.layout.package-pyproject')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'layout', 'package-pyproject')
    assert (
        spec.module == 'di_effect_tooling.repo.policy.checks.cli.layout.pyproject.package_pyproject'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_path_glob_selectors_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.paths.glob-selectors')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'paths', 'glob-selectors')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.paths.glob_selectors'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_path_resolution_wrappers_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.paths.resolution-wrappers')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'paths', 'resolution-wrappers')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.paths.resolution_wrappers'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_policy_entrypoint_bootstrap_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.policy.entrypoint-bootstrap')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'policy', 'entrypoint-bootstrap')
    assert (
        spec.module
        == 'di_effect_tooling.repo.policy.checks.cli.command_surfaces.entrypoint_bootstrap'
    )
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_policy_tool_shells_is_registered_as_cyclopts_pilot() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.check.policy.tool-shells')

    assert spec is not None
    assert spec.path == ('repo', 'check', 'policy', 'tool-shells')
    assert spec.module == 'di_effect_tooling.repo.policy.checks.cli.command_surfaces.tool_shells'
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP
