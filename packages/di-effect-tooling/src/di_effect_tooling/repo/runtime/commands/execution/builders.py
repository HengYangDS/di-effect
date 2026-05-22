"""Shared repository runtime command builders.

Responsibility: build normalized repo runtime commands for policy, tests, docs automation, MCP gates, and workflow dispatch.
Usage: import from repo runtime, workflow runtimes, pipeline planners, and thin script facades.
Boundary: command vector construction only; no subprocess execution or workflow orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import sys

from attrs import frozen

from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_module_command,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    build_command_plane_changed_scope_source_states,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    select_command_plane_changed_scope_source,
)

# ============================================================================
# Types and Constants
# ============================================================================

Command = list[str]

# ============================================================================
# Public API
# ============================================================================


@frozen
class AgenticWorkflowCommandSpec:
    """Command-plane options for one agentic workflow invocation."""

    profile: str
    git_config: str
    evidence_tag: str
    mcp_profile: str
    work_provider: str
    continue_on_failure: bool
    verbose_output: bool
    enforce_mcp_gates: bool = True
    mcp_gate_strict: bool = True
    commit_plan: bool = True
    commit_execute: bool = False


def build_policy_command(
    mode: str,
    *,
    profile: str | None = None,
    governance_facts_manifest: str | None = None,
    working_tree_scope: bool = False,
    frontloaded_scope: bool = False,
    module_entrypoint: bool = True,
) -> Command | None:
    """Build the normalized repo policy command for one mode."""
    _ = module_entrypoint
    normalized = str(mode or '').strip().lower()
    if normalized == 'none':
        return None
    if normalized == 'fast':
        return build_policy_cli_command(
            fast=True,
            profile=profile,
            governance_facts_manifest=governance_facts_manifest,
            working_tree_scope=working_tree_scope,
            frontloaded_scope=frontloaded_scope,
        )
    if normalized == 'changed':
        return build_policy_cli_command(
            changed_only=True,
            profile=profile,
            governance_facts_manifest=governance_facts_manifest,
            working_tree_scope=working_tree_scope,
            frontloaded_scope=frontloaded_scope,
        )
    return build_policy_cli_command(
        policy_mode=normalized,
        profile=profile,
        governance_facts_manifest=governance_facts_manifest,
        working_tree_scope=working_tree_scope,
        frontloaded_scope=frontloaded_scope,
    )


def build_policy_cli_command(
    *,
    policy_mode: str | None = None,
    profile: str | None = None,
    changed_only: bool = False,
    fast: bool = False,
    governance_facts_manifest: str | None = None,
    working_tree_scope: bool = False,
    frontloaded_scope: bool = False,
) -> Command:
    """Build one explicit policy CLI command."""
    normalized_mode = str(policy_mode or '').strip().lower()
    governance_manifest = str(governance_facts_manifest or '').strip()
    selected_source = _select_changed_scope_source(
        tool_id='policy.run',
        governance_facts_manifest=governance_manifest,
        working_tree_scope=working_tree_scope,
        frontloaded_scope=frontloaded_scope,
        diff=False,
        require_scope=_policy_command_requires_scope(
            policy_mode=normalized_mode,
            changed_only=changed_only,
            fast=fast,
        ),
    )
    command = _build_public_tool_command('policy.run')
    if normalized_mode:
        command.extend(['--mode', normalized_mode])
    profile_token = str(profile or '').strip()
    if profile_token:
        command.extend(['--profile', profile_token])
    if fast:
        command.append('--fast')
    if changed_only:
        command.append('--changed-only')
    if selected_source == 'governance_facts_manifest':
        command.extend(['--governance-facts-manifest', governance_manifest])
    elif selected_source == 'working_tree_scope':
        command.append('--working-tree-scope')
    return command


def build_test_command(
    mode: str,
    *,
    changed_modes_supported: bool = True,
    governance_facts_manifest: str | None = None,
    working_tree_scope: bool = False,
    frontloaded_scope: bool = False,
) -> Command | None:
    """Build the repo test command for one mode."""
    if mode == 'none':
        return None
    normalized = str(mode or '').strip().lower()
    if changed_modes_supported and normalized == 'changed-fast':
        return build_changed_tests_command(
            fast=True,
            governance_facts_manifest=governance_facts_manifest,
            working_tree_scope=working_tree_scope,
            frontloaded_scope=frontloaded_scope,
        )
    if changed_modes_supported and normalized == 'changed':
        return build_changed_tests_command(
            governance_facts_manifest=governance_facts_manifest,
            working_tree_scope=working_tree_scope,
            frontloaded_scope=frontloaded_scope,
        )
    command = _build_public_tool_command('test.run')
    if normalized == 'fast':
        command.append('--fast')
    return command


def build_changed_tests_command(
    *,
    fast: bool = False,
    workers: int | None = None,
    fallback: str | None = None,
    governance_facts_manifest: str | None = None,
    working_tree_scope: bool = False,
    frontloaded_scope: bool = False,
) -> Command:
    """Build one changed-tests command."""
    governance_manifest = str(governance_facts_manifest or '').strip()
    selected_source = _select_changed_scope_source(
        tool_id='test.changed',
        governance_facts_manifest=governance_manifest,
        working_tree_scope=working_tree_scope,
        frontloaded_scope=frontloaded_scope,
        diff=False,
        require_scope=True,
    )
    command = _build_public_tool_command('test.changed')
    if fast:
        command.append('--fast')
    if workers is not None:
        command.extend(['--workers', str(max(1, int(workers)))])
    fallback_value = str(fallback or '').strip().lower()
    if fallback_value:
        command.extend(['--fallback', fallback_value])
    if selected_source == 'governance_facts_manifest':
        command.extend(['--governance-facts-manifest', governance_manifest])
        return command
    if selected_source == 'working_tree_scope':
        command.append('--working-tree-scope')
    return command


def build_mcp_gate_command(
    *,
    profile: str,
    stage: str,
    strict: bool,
) -> Command:
    """Build one MCP stage-gate command."""
    _ = stage
    command = _build_public_tool_command(
        'repo.check.mcp.render',
        '--profile',
        profile,
    )
    _ = strict
    return command


def build_agentic_workflow_command(spec: AgenticWorkflowCommandSpec) -> Command:
    """Build one `run_agentic_workflow` invocation with explicit boolean semantics."""
    command = _build_public_tool_command(
        'repo.workflow.agentic',
        '--profile',
        spec.profile,
        '--git-config',
        spec.git_config,
        '--evidence-tag',
        spec.evidence_tag,
        '--mcp-profile',
        spec.mcp_profile,
        '--work-provider',
        spec.work_provider,
        '--commit-plan' if spec.commit_plan else '--no-commit-plan',
        '--commit-execute' if spec.commit_execute else '--no-commit-execute',
        '--enforce-mcp-gates' if spec.enforce_mcp_gates else '--no-enforce-mcp-gates',
        '--mcp-gate-strict' if spec.mcp_gate_strict else '--mcp-gate-basic',
        '--continue-on-failure' if spec.continue_on_failure else '--stop-on-failure',
    )
    if spec.verbose_output:
        command.append('--verbose-output')
    return command


# ============================================================================
# Private Helpers
# ============================================================================


def _build_public_command(module: str, *args: str) -> Command:
    return build_required_command_plane_module_command(
        module,
        *args,
        python_executable=sys.executable,
    )


def _build_public_tool_command(tool_id: str, *args: str) -> Command:
    return build_required_command_plane_tool_command(
        tool_id,
        *args,
        python_executable=sys.executable,
    )


def _policy_command_requires_scope(
    *,
    policy_mode: str,
    changed_only: bool,
    fast: bool,
) -> bool:
    return fast or changed_only or policy_mode in {'fast', 'local'}


def _select_changed_scope_source(
    *,
    tool_id: str,
    governance_facts_manifest: str,
    working_tree_scope: bool,
    frontloaded_scope: bool,
    diff: bool,
    require_scope: bool,
) -> str:
    source_states = build_command_plane_changed_scope_source_states(
        tool_id,
        governance_facts_manifest=governance_facts_manifest,
        working_tree_scope=working_tree_scope,
        frontloaded_scope=frontloaded_scope,
        diff=diff,
    )
    return select_command_plane_changed_scope_source(
        tool_id,
        source_states=source_states,
        require_scope=require_scope,
    )
