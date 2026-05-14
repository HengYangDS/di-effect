"""Tests for task-worktree MCP post-create commands."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.post_create.mcp as module
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_sync_project_local_mcp_configs_runs_public_command_plane_command(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    commands = []
    monkeypatch.setattr(
        module,
        'build_post_create_command_env',
        lambda root, env: {'DI_EFFECT_REPO_ROOT': str(root), 'PATH': 'repo-bin'},
    )
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: commands.append((command, kwargs)) or command_result(),
    )

    module.sync_project_local_mcp_configs(tmp_path)

    assert commands == [
        (
            build_required_command_plane_tool_command(
                'workspace.mcp.sync-local-clients',
                '--profile',
                module.authoritative_repo_local_profile(),
            ),
            {
                'cwd': tmp_path,
                'env': {
                    'DI_EFFECT_REPO_ROOT': str(tmp_path),
                    'PATH': 'repo-bin',
                },
                'capture_output': True,
                'encoding': 'utf-8',
            },
        )
    ]


def test_sync_project_local_mcp_configs_can_ensure_venv(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    commands = []
    monkeypatch.setattr(
        module,
        'build_post_create_command_env',
        lambda root, env: {'DI_EFFECT_REPO_ROOT': str(root), 'PATH': 'repo-bin'},
    )
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: commands.append((command, kwargs)) or command_result(),
    )

    module.sync_project_local_mcp_configs(tmp_path, ensure_venv=True)

    assert commands[0][0] == build_required_command_plane_tool_command(
        'workspace.mcp.sync-local-clients',
        '--profile',
        module.authoritative_repo_local_profile(),
        '--ensure-venv',
    )
