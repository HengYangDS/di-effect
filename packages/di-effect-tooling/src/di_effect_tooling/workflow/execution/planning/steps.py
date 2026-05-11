"""Agentic workflow step planning.

Responsibility: compose work-provider, MCP, policy, docs, and runtime steps.
Usage: import from the agentic workflow command owner and focused planning tests.
Boundary: step metadata only; execution lives in workflow execution support.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

import di_effect_compat.runtime.attrs as attrs
import di_effect_tooling.repo.runtime.commands.checks.docs.commands as docs_command_kernel
import di_effect_tooling.repo.runtime.commands.execution.builders as shared_command_kernel
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)

from .commands import build_commit_command

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class StepPlanOptions:
    """Normalized agentic workflow step planning options."""

    policy_mode: str
    test_mode: str
    docs_mode: str
    workflow_id: str
    runtime_provider: str
    mcp_profile: str
    work_provider: str
    require_work_provider_ready: bool
    enforce_single_master_lock: bool
    allow_adapter_work_provider: bool
    enforce_mcp_gates: bool
    mcp_gate_strict: bool


def build_steps(args: object, *, options: StepPlanOptions) -> List[dict]:
    """Build ordered agentic workflow steps."""
    steps: List[dict] = []
    if options.require_work_provider_ready:
        steps.append(_work_provider_readiness_step(options))
    if options.enforce_mcp_gates:
        steps.append(_mcp_gate_step('plan', options))
    _append_optional(
        steps,
        'Policy gate',
        shared_command_kernel.build_policy_command(options.policy_mode, working_tree_scope=True),
    )
    _append_optional(
        steps,
        'Test gate',
        shared_command_kernel.build_test_command(options.test_mode, working_tree_scope=True),
    )
    _append_optional(
        steps, 'Docs gate', docs_command_kernel.build_docs_checks_command(options.docs_mode)
    )
    if options.enforce_mcp_gates:
        steps.extend(_mcp_gate_step(stage, options) for stage in ('edit', 'validate', 'release'))
    if bool(getattr(args, 'commit_plan', False)):
        steps.append(_runtime_commit_step(args, options, plan=True))
    if bool(getattr(args, 'commit_execute', False)):
        steps.append(_runtime_commit_step(args, options, plan=False))
    return steps


def build_docs_auto_optimize_command(mode: str) -> Optional[List[str]]:
    """Build the docs auto-optimization command for one workflow mode."""
    normalized = str(mode or '').strip().lower()
    if normalized == 'none':
        return None
    return docs_command_kernel.build_docs_automation_command(
        apply=True,
        checks=True,
        workflow_skip_likec4=True,
        compare_cache=True,
        fallback_full_scope=normalized == 'full',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _append_optional(steps: List[dict], label: str, command: Optional[List[str]]) -> None:
    if command:
        steps.append({'label': label, 'command': list(command), 'required': True})


def _work_provider_readiness_step(options: StepPlanOptions) -> dict:
    command = build_required_command_plane_tool_command(
        'repo.check.runtime.work-tracking.provider-status',
        '--provider',
        options.work_provider,
    )
    if options.mcp_profile:
        command.extend(['--mcp-profile', options.mcp_profile])
    command.append('--json-output')
    if options.require_work_provider_ready:
        command.append('--require-ready')
    command.append(
        '--enforce-single-master' if options.enforce_single_master_lock else '--allow-non-master'
    )
    command.append(
        '--allow-adapter-mode' if options.allow_adapter_work_provider else '--disallow-adapter-mode'
    )
    return {
        'label': 'Work provider readiness',
        'command': command,
        'required': True,
    }


def _mcp_gate_step(stage: str, options: StepPlanOptions) -> dict:
    return {
        'label': f'MCP gate ({stage})',
        'command': shared_command_kernel.build_mcp_gate_command(
            profile=options.mcp_profile,
            stage=stage,
            strict=options.mcp_gate_strict,
        ),
        'required': True,
    }


def _runtime_commit_step(args: object, options: StepPlanOptions, *, plan: bool) -> dict:
    action = 'plan' if plan else 'execute'
    return {
        'label': f'Runtime commit {action} ({options.runtime_provider})',
        'command': build_commit_command(
            plan=plan,
            workflow_id=options.workflow_id,
            git_config=str(getattr(args, 'git_config', '') or ''),
            push=bool(getattr(args, 'commit_push', False)),
            runtime_provider=options.runtime_provider,
        ),
        'required': True,
    }
