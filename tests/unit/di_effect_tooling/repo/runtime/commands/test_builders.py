"""Tests for shared repo runtime command builders."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.runtime.commands.checks.docs.commands as docs_module
import di_effect_tooling.repo.runtime.commands.checks.repo.dependencies as dependencies_module
import di_effect_tooling.repo.runtime.commands.checks.repo.worktree as worktree_module
import di_effect_tooling.repo.runtime.commands.execution.builders as module
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)

# ============================================================================
# Tests
# ============================================================================


def test_build_policy_command_emits_canonical_module_commands() -> None:
    assert module.build_policy_command('fast', working_tree_scope=True) == (
        module.build_required_command_plane_tool_command(
            'policy.run',
            '--fast',
            '--working-tree-scope',
            python_executable=module.sys.executable,
        )
    )
    assert module.build_policy_command('changed', frontloaded_scope=True) == (
        module.build_required_command_plane_tool_command(
            'policy.run',
            '--changed-only',
            python_executable=module.sys.executable,
        )
    )
    assert module.build_policy_command('local', frontloaded_scope=True) == (
        module.build_required_command_plane_tool_command(
            'policy.run',
            '--mode',
            'local',
            python_executable=module.sys.executable,
        )
    )
    assert module.build_policy_command('full') == module.build_required_command_plane_tool_command(
        'policy.run',
        '--mode',
        'full',
        python_executable=module.sys.executable,
    )


def test_build_policy_cli_command_supports_explicit_mode_and_changed_scope() -> None:
    assert module.build_policy_cli_command(
        policy_mode='local',
        changed_only=True,
        working_tree_scope=True,
    ) == (
        module.build_required_command_plane_tool_command(
            'policy.run',
            '--mode',
            'local',
            '--changed-only',
            '--working-tree-scope',
            python_executable=module.sys.executable,
        )
    )


def test_build_policy_cli_command_supports_governance_facts_manifest() -> None:
    assert module.build_policy_cli_command(
        policy_mode='local',
        changed_only=True,
        governance_facts_manifest='var/artifacts/autonomy/governance.json',
    ) == module.build_required_command_plane_tool_command(
        'policy.run',
        '--mode',
        'local',
        '--changed-only',
        '--governance-facts-manifest',
        'var/artifacts/autonomy/governance.json',
        python_executable=module.sys.executable,
    )


def test_build_policy_cli_command_supports_explicit_profile() -> None:
    assert module.build_policy_cli_command(
        policy_mode='full',
        profile='full-cached',
    ) == module.build_required_command_plane_tool_command(
        'policy.run',
        '--mode',
        'full',
        '--profile',
        'full-cached',
        python_executable=module.sys.executable,
    )


def test_build_policy_command_forwards_governance_facts_manifest() -> None:
    assert module.build_policy_command(
        'changed',
        governance_facts_manifest='var/artifacts/autonomy/governance.json',
    ) == module.build_required_command_plane_tool_command(
        'policy.run',
        '--changed-only',
        '--governance-facts-manifest',
        'var/artifacts/autonomy/governance.json',
        python_executable=module.sys.executable,
    )


def test_build_policy_builders_require_one_explicit_changed_scope_source() -> None:
    with pytest.raises(
        ValueError,
        match=(
            'policy changed-only execution requires explicit scope or front-loaded governance '
            'facts; use --governance-facts-manifest, --working-tree-scope, or --base/--head'
        ),
    ):
        module.build_policy_command('fast')

    with pytest.raises(
        ValueError,
        match='policy changed-only execution must declare exactly one scope source',
    ):
        module.build_policy_cli_command(
            policy_mode='local',
            governance_facts_manifest='var/artifacts/autonomy/governance.json',
            working_tree_scope=True,
        )


def test_build_test_command_preserves_changed_mode_fallback_when_disabled() -> None:
    assert module.build_test_command(
        'changed-fast',
        working_tree_scope=True,
    ) == module.build_required_command_plane_tool_command(
        'test.changed',
        '--fast',
        '--working-tree-scope',
        python_executable=module.sys.executable,
    )
    assert module.build_test_command('changed-fast', changed_modes_supported=False) == (
        module.build_required_command_plane_tool_command(
            'test.run',
            python_executable=module.sys.executable,
        )
    )


def test_build_changed_test_builders_require_one_explicit_scope_source() -> None:
    with pytest.raises(
        ValueError,
        match=(
            'changed-tests execution requires explicit scope or front-loaded governance facts; '
            'use --governance-facts-manifest, --working-tree-scope, or --base/--head'
        ),
    ):
        module.build_changed_tests_command()

    with pytest.raises(
        ValueError,
        match='changed-tests execution must declare exactly one scope source',
    ):
        module.build_changed_tests_command(
            governance_facts_manifest='var/artifacts/autonomy/governance.json',
            working_tree_scope=True,
        )


def test_build_changed_tests_command_supports_extended_flags() -> None:
    assert module.build_changed_tests_command(
        fast=True,
        workers=3,
        fallback='none',
        working_tree_scope=True,
    ) == module.build_required_command_plane_tool_command(
        'test.changed',
        '--fast',
        '--workers',
        '3',
        '--fallback',
        'none',
        '--working-tree-scope',
        python_executable=module.sys.executable,
    )


def test_build_changed_tests_command_supports_working_tree_scope() -> None:
    assert module.build_changed_tests_command(
        fallback='none',
        working_tree_scope=True,
    ) == module.build_required_command_plane_tool_command(
        'test.changed',
        '--fallback',
        'none',
        '--working-tree-scope',
        python_executable=module.sys.executable,
    )


def test_build_changed_tests_command_supports_governance_facts_manifest() -> None:
    assert module.build_changed_tests_command(
        fast=True,
        workers=3,
        fallback='none',
        governance_facts_manifest='var/artifacts/autonomy/governance.json',
    ) == module.build_required_command_plane_tool_command(
        'test.changed',
        '--fast',
        '--workers',
        '3',
        '--fallback',
        'none',
        '--governance-facts-manifest',
        'var/artifacts/autonomy/governance.json',
        python_executable=module.sys.executable,
    )


def test_build_changed_tests_command_supports_frontloaded_scope_without_extra_flags() -> None:
    assert module.build_changed_tests_command(
        fast=True,
        fallback='none',
        frontloaded_scope=True,
    ) == module.build_required_command_plane_tool_command(
        'test.changed',
        '--fast',
        '--fallback',
        'none',
        python_executable=module.sys.executable,
    )


def test_build_docs_automation_command_supports_explicit_boolean_flags() -> None:
    assert docs_module.build_docs_automation_command(
        apply=False,
        checks=False,
        workflow_skip_likec4=True,
        compare_cache=False,
        fallback_full_scope=True,
        fail_on_unfixed=True,
    ) == build_required_command_plane_tool_command(
        'docs.optimize',
        '--detect-only',
        '--no-checks',
        '--workflow-skip-likec4',
        '--no-compare-cache',
        '--fallback-full-scope',
        '--fail-on-unfixed',
        python_executable=module.sys.executable,
    )


def test_build_docs_checks_command_supports_fast_and_none_modes() -> None:
    assert docs_module.build_docs_checks_command(
        'fast'
    ) == build_required_command_plane_tool_command(
        'docs.check.fast',
        python_executable=module.sys.executable,
    )
    assert docs_module.build_docs_checks_command(
        'full'
    ) == build_required_command_plane_tool_command(
        'docs.check.run',
        python_executable=module.sys.executable,
    )
    assert docs_module.build_docs_checks_command('none') is None


def test_build_repo_dependency_check_command_emits_canonical_command_plane_commands() -> None:
    assert dependencies_module.build_repo_dependency_check_command(
        'consistency'
    ) == build_required_command_plane_tool_command(
        'repo.check.dependencies.consistency',
        python_executable=module.sys.executable,
    )
    assert dependencies_module.build_repo_dependency_check_command(
        'lock-markers'
    ) == build_required_command_plane_tool_command(
        'repo.check.dependencies.lock-markers',
        python_executable=module.sys.executable,
    )


def test_build_repo_worktree_check_command_emits_canonical_command_plane_commands() -> None:
    assert worktree_module.build_repo_worktree_check_command(
        'primary-branch'
    ) == build_required_command_plane_tool_command(
        'repo.check.worktree.primary-branch',
        python_executable=module.sys.executable,
    )
    assert worktree_module.build_repo_worktree_check_command(
        'single-writer',
        '--json',
    ) == build_required_command_plane_tool_command(
        'repo.check.worktree.single-writer',
        '--json',
        python_executable=module.sys.executable,
    )


def test_build_mcp_gate_command_appends_json_and_optional_strict() -> None:
    strict_command = module.build_mcp_gate_command(
        profile='default',
        stage='validate',
        strict=True,
    )
    basic_command = module.build_mcp_gate_command(
        profile='default',
        stage='validate',
        strict=False,
    )

    assert strict_command == module.build_required_command_plane_tool_command(
        'repo.check.mcp.render',
        '--profile',
        'default',
        python_executable=module.sys.executable,
    )
    assert basic_command == module.build_required_command_plane_tool_command(
        'repo.check.mcp.render',
        '--profile',
        'default',
        python_executable=module.sys.executable,
    )


def test_build_agentic_workflow_command_emits_explicit_boolean_flags() -> None:
    command = module.build_agentic_workflow_command(
        module.AgenticWorkflowCommandSpec(
            profile='hardening',
            git_config='.config/tooling/control_plane/profiles/unattended.toml',
            evidence_tag='tag-1',
            mcp_profile='default',
            work_provider='control_plane',
            continue_on_failure=False,
            verbose_output=True,
            enforce_mcp_gates=False,
            mcp_gate_strict=False,
            commit_plan=False,
            commit_execute=True,
        )
    )

    assert command == module.build_required_command_plane_tool_command(
        'repo.workflow.agentic',
        '--profile',
        'hardening',
        '--git-config',
        '.config/tooling/control_plane/profiles/unattended.toml',
        '--evidence-tag',
        'tag-1',
        '--mcp-profile',
        'default',
        '--work-provider',
        'control_plane',
        '--no-commit-plan',
        '--commit-execute',
        '--no-enforce-mcp-gates',
        '--mcp-gate-basic',
        '--stop-on-failure',
        '--verbose-output',
        python_executable=module.sys.executable,
    )
