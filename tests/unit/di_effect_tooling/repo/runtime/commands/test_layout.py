"""Tests for repo-layout command builders."""

# ============================================================================
# Imports
# ============================================================================

import sys

import di_effect_tooling.repo.runtime.commands.checks.repo.layout as module
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)

# ============================================================================
# Tests
# ============================================================================


def test_build_repo_layout_check_command_uses_registered_public_surface() -> None:
    assert module.build_repo_layout_check_command('repo-root') == (
        build_required_command_plane_tool_command(
            'repo.check.layout.repo-root',
            python_executable=sys.executable,
        )
    )


def test_build_repo_layout_check_command_forwards_extra_args() -> None:
    assert module.build_repo_layout_check_command(
        'githooks',
        '--changed-only',
        '--base',
        'HEAD~1',
    ) == build_required_command_plane_tool_command(
        'repo.check.layout.githooks',
        '--changed-only',
        '--base',
        'HEAD~1',
        python_executable=sys.executable,
    )
