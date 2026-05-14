"""Tests for task-worktree control-plane post-create commands."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.post_create.control_plane as module
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_initialize_control_plane_runtime_runs_control_plane_init(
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

    module.initialize_control_plane_runtime(tmp_path)

    assert commands == [
        (
            module.build_control_plane_cli_command('init', python_executable=module.sys.executable),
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
