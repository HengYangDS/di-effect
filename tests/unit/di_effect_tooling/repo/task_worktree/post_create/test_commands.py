"""Tests for di_effect_tooling.repo.task_worktree.post_create.commands."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

import pytest

import di_effect_tooling.repo.task_worktree.post_create.commands as module
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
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
        'apply_pythonpath',
        lambda **kwargs: {'PATH': 'repo-bin', 'PYTHONPATH': str(kwargs['root'])},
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
                    'PYTHONPATH': str(tmp_path),
                },
                'capture_output': True,
                'encoding': 'utf-8',
            },
        )
    ]


def test_apply_ide_template_runs_public_command_plane_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    commands = []
    monkeypatch.setattr(
        module,
        'apply_pythonpath',
        lambda **kwargs: {'PATH': 'repo-bin', 'PYTHONPATH': str(kwargs['root'])},
    )
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: commands.append((command, kwargs)) or command_result(),
    )

    module.apply_ide_template(tmp_path)

    assert commands == [
        (
            build_required_command_plane_tool_command(
                'workspace.ide.apply',
                '--ide-dir',
                '.idea',
            ),
            {
                'cwd': tmp_path,
                'env': {
                    'DI_EFFECT_REPO_ROOT': str(tmp_path),
                    'PATH': 'repo-bin',
                    'PYTHONPATH': str(tmp_path),
                },
                'capture_output': True,
                'encoding': 'utf-8',
            },
        )
    ]


def test_apply_ide_template_raises_on_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        module,
        'run_command',
        lambda *_args, **_kwargs: command_result(returncode=1, stderr='boom'),
    )

    try:
        module.apply_ide_template(tmp_path)
    except RuntimeError as exc:
        assert 'Failed to apply PyCharm template' in str(exc)
        assert 'boom' in str(exc)
    else:
        raise AssertionError('Expected IDE template application failure')


def test_sync_project_local_mcp_configs_runs_public_command_plane_command(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    commands = []
    monkeypatch.setattr(
        module,
        'apply_pythonpath',
        lambda **kwargs: {'PATH': 'repo-bin', 'PYTHONPATH': str(kwargs['root'])},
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
                '--ensure-venv',
            ),
            {
                'cwd': tmp_path,
                'env': {
                    'DI_EFFECT_REPO_ROOT': str(tmp_path),
                    'PATH': 'repo-bin',
                    'PYTHONPATH': str(tmp_path),
                },
                'capture_output': True,
                'encoding': 'utf-8',
            },
        )
    ]


def test_command_env_binds_target_worktree_and_unsets_parent_python(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    def fake_apply_pythonpath(**kwargs: object) -> Dict[str, str]:
        captured.update(kwargs)
        return {'DI_EFFECT_PYTHON': '/primary/python', 'PATH': 'path'}

    monkeypatch.setattr(module, 'apply_pythonpath', fake_apply_pythonpath)

    env = module._command_env(tmp_path, {'DI_EFFECT_PYTHON': '/primary/python'})  # noqa: SLF001

    assert captured == {
        'env': {'DI_EFFECT_PYTHON': '/primary/python'},
        'root': tmp_path,
        'bind_current_python': False,
    }
    assert env['DI_EFFECT_REPO_ROOT'] == str(tmp_path)
    assert 'DI_EFFECT_PYTHON' not in env
