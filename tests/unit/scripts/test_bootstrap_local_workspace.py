"""Tests for scripts.ops.bootstrap_local_workspace."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.ops import bootstrap_local_workspace as module

# ============================================================================
# Tests
# ============================================================================


def test_apply_runs_canonical_bootstrap_sequence(monkeypatch, tmp_path: Path):
    calls = {}

    def _fake_apply_workspace(**kwargs):
        calls.update(kwargs)
        return 0

    monkeypatch.setattr(module, 'apply_workspace', _fake_apply_workspace)

    code = module._apply(  # noqa: SLF001
        root=tmp_path,
        args=SimpleNamespace(
            host_env_manager='',
            work_provider='gitlab',
            mcp_profile='',
            ide='pycharm',
            dry_run=False,
        ),
    )

    assert code == 0
    assert calls == {
        'root': tmp_path,
        'host_env_manager': '',
        'work_provider': 'gitlab',
        'mcp_profile': '',
        'ide': 'pycharm',
        'dry_run': False,
    }


def test_apply_auto_mode_skips_pycharm_steps_without_local_idea(monkeypatch, tmp_path: Path):
    calls = {}

    def _fake_apply_workspace(**kwargs):
        calls.update(kwargs)
        return 0

    monkeypatch.setattr(module, 'apply_workspace', _fake_apply_workspace)

    code = module._apply(  # noqa: SLF001
        root=tmp_path,
        args=SimpleNamespace(
            host_env_manager='',
            work_provider='',
            mcp_profile='',
            ide='',
            dry_run=False,
        ),
    )

    assert code == 0
    assert calls == {
        'root': tmp_path,
        'host_env_manager': '',
        'work_provider': '',
        'mcp_profile': '',
        'ide': '',
        'dry_run': False,
    }


def test_doctor_requires_ready_host_env(monkeypatch, tmp_path: Path):
    calls = {}

    def _fake_doctor_workspace(**kwargs):
        calls.update(kwargs)
        return 1

    monkeypatch.setattr(module, 'doctor_workspace', _fake_doctor_workspace)

    code = module._doctor(  # noqa: SLF001
        root=tmp_path,
        args=SimpleNamespace(
            host_env_manager='',
            work_provider='',
            mcp_profile='',
            ide='',
            dry_run=False,
        ),
    )

    assert code == 1
    assert calls == {
        'root': tmp_path,
        'host_env_manager': '',
        'work_provider': '',
        'mcp_profile': '',
        'ide': '',
        'dry_run': False,
    }
