"""Cutover rollout command-row projection.

Responsibility: assemble cutover-stage rollout gate rows from canonical context providers.
Usage: call build_cutover_stage_commands from the cutover command surface.
Boundary: command-row construction only; execution and report writing stay outside this module.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Dict
from typing import List

import di_effect_tooling.repo.autonomy.rollout.assembly.cutover.context as context
from di_effect_tooling.process.commands.rows import build_command_row
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.commands.checks.control_plane.public import (
    build_control_plane_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import build_docs_tool_command
from di_effect_tooling.repo.runtime.commands.checks.governance.repo import (
    build_repo_governance_check_command,
)

# ============================================================================
# Types and Constants
# ============================================================================

_OPTIONAL_CUTOVER_GATES = (
    (
        'DI_EFFECT_CUTOVER_STAGE_STABILITY_WINDOW',
        'repo.workflow.stability-window',
        'stability-window gate',
    ),
    (
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH',
        'repo.workflow.master-switch-drill',
        'master-switch drill gate',
    ),
    (
        'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT',
        'repo.workflow.master-switch-snapshot',
        'master-switch snapshot gate',
    ),
)

# ============================================================================
# Public API
# ============================================================================


def build_cutover_stage_commands(*, fast: bool) -> List[Dict[str, object]]:
    """Build cutover-stage rollout command rows."""
    provider = context.default_master_provider()
    adapter = context.default_adapter_provider(provider)
    mcp_profile = context.mcp_profile_for_provider(adapter)
    rows = [
        _residue_marker_row(fast=fast),
        _docos_rollout_row(fast=fast),
        build_command_row(
            build_control_plane_check_command(
                'backend',
                '--provider',
                provider,
                '--adapter',
                adapter,
                '--mcp-profile',
                mcp_profile,
            ),
            stage='cutover',
            label='provider readiness gate',
        ),
    ]
    rows.extend(_optional_cutover_rows())
    return rows


# ============================================================================
# Private Helpers
# ============================================================================


def _residue_marker_row(*, fast: bool) -> Dict[str, object]:
    scope_arg = '--changed-only' if fast else '--full-scope'
    command = build_repo_governance_check_command('residue-boundary', scope_arg)
    if not fast:
        command.append('--exclude-tests')
    return build_command_row(command, stage='cutover', label='residue boundary gate')


def _docos_rollout_row(*, fast: bool) -> Dict[str, object]:
    metadata: Dict[str, object] = {'stage': 'cutover', 'label': 'docos rollout check lane'}
    if fast:
        metadata['expected_exit_codes'] = [0, 1]
    return build_command_row(
        build_docs_tool_command('release.rollout', '--mode', 'check'),
        **metadata,
    )


def _optional_cutover_rows() -> List[Dict[str, object]]:
    rows = []
    for env_key, tool_id, label in _OPTIONAL_CUTOVER_GATES:
        if not _enabled(env_key):
            continue
        command = build_command_plane_tool_command(tool_id)
        if command is None:
            message = f'optional cutover gate is not registered on the command plane: {tool_id}'
            raise RuntimeError(message)
        rows.append(build_command_row(command, stage='cutover', label=label))
    return rows


def _enabled(env_key: str) -> bool:
    return os.environ.get(env_key, '').strip().lower() in {'1', 'true', 'yes', 'on'}
