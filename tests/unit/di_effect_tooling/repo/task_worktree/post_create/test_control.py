"""Tests for di_effect_tooling.repo.task_worktree.post_create.control."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.post_create.control as module

# ============================================================================
# Tests
# ============================================================================


def test_run_post_create_actions_executes_optional_mcp_and_ide_bootstrap(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {
        'init': [],
        'sync_mcp': [],
        'apply': [],
        'launcher': [],
        'launch': [],
    }
    monkeypatch.setattr(
        module,
        'initialize_control_plane_runtime',
        lambda root, **kwargs: calls['init'].append((root, kwargs)),
    )
    monkeypatch.setattr(
        module,
        'apply_ide_template',
        lambda root, **kwargs: calls['apply'].append((root, kwargs)),
    )
    monkeypatch.setattr(
        module,
        'sync_project_local_mcp_configs',
        lambda root, **kwargs: calls['sync_mcp'].append((root, kwargs)),
    )
    monkeypatch.setattr(
        module,
        'resolve_pycharm_launcher',
        lambda raw: calls['launcher'].append(raw) or 'pycharm64.exe',
    )
    monkeypatch.setattr(
        module,
        'launch_pycharm',
        lambda *, launcher, worktree_root: calls['launch'].append((launcher, worktree_root)),
    )

    result = module.run_post_create_actions(
        tmp_path,
        ide_apply=True,
        mcp_sync_local_clients=True,
        mcp_ensure_venv=True,
        open_pycharm=True,
        pycharm_launcher='custom-pycharm',
        python_executable='/usr/bin/python3',
    )

    assert result.control_plane_initialized is True
    assert result.project_mcp_synced is True
    assert result.ide_template_applied is True
    assert result.pycharm_launched is True
    assert result.launcher == 'pycharm64.exe'
    assert calls['init'] == [(tmp_path, {'python_executable': '/usr/bin/python3', 'env': None})]
    assert calls['sync_mcp'] == [(tmp_path, {'ensure_venv': True, 'env': None})]
    assert calls['apply'] == [(tmp_path, {'env': None})]
    assert calls['launcher'] == ['custom-pycharm']
    assert calls['launch'] == [('pycharm64.exe', tmp_path)]


def test_run_post_create_actions_skips_mcp_sync_by_default(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {
        'init': [],
        'sync_mcp': [],
    }
    monkeypatch.setattr(
        module,
        'initialize_control_plane_runtime',
        lambda root, **kwargs: calls['init'].append((root, kwargs)),
    )
    monkeypatch.setattr(
        module,
        'sync_project_local_mcp_configs',
        lambda root, **kwargs: calls['sync_mcp'].append((root, kwargs)),
    )

    result = module.run_post_create_actions(tmp_path)

    assert result.control_plane_initialized is True
    assert result.project_mcp_synced is False
    assert calls['init'] == [(tmp_path, {'python_executable': module.sys.executable, 'env': None})]
    assert calls['sync_mcp'] == []
