"""Tests for scripts.run.run_work_tracking_provider."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_work_tracking_provider as module

# ============================================================================
# Tests
# ============================================================================


def test_run_passes_loaded_env_to_provider_and_runtime_checks(monkeypatch, tmp_path: Path):
    captured = {}

    def _load_env(**kwargs):
        captured['load_env'] = kwargs
        return (
            {
                'DI_EFFECT_YOUTRACK_URL': 'http://localhost:8081',
                'YOUTRACK_MCP_URL': 'http://localhost:8081/mcp',
            },
            {'used_mcp_auth_token_fallback': False},
        )

    def _lock_status(_provider, **kwargs):
        captured['lock_status'] = kwargs
        return {
            'provider': 'youtrack',
            'allowed_providers': ['youtrack'],
            'ready': True,
            'single_master_provider': 'youtrack',
            'control_plane_locked': True,
            'violations': [],
        }

    def _runtime_probe(_provider, **kwargs):
        captured['runtime_probe'] = kwargs
        return {
            'runtime_ready': True,
            'runtime_checked': True,
            'runtime_endpoint': 'http://localhost:8081/mcp',
            'runtime_detail': 'local endpoint is reachable',
        }

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'load_work_tracking_env', _load_env)
    monkeypatch.setattr(module, 'resolve_control_plane_lock_status', _lock_status)
    monkeypatch.setattr(module, 'resolve_work_provider_runtime_probe', _runtime_probe)
    monkeypatch.setattr(
        module, 'resolve_work_provider_summary', lambda _provider, **kwargs: str(kwargs['environ'])
    )
    monkeypatch.setattr(
        module,
        'render_work_provider_runtime_probe_summary',
        lambda payload: str(payload['runtime_detail']),
    )

    code = module._run(
        SimpleNamespace(
            provider='youtrack',
            require_ready=False,
            require_runtime=False,
            runtime_timeout=2.0,
            enforce_single_master=True,
            allow_adapter_mode=False,
            mcp_profile=None,
            env_file='.config/env/tools/.env.tools.local',
            no_env_file=False,
            use_mcp_auth_token_fallback=True,
            json_output=False,
        )
    )

    assert code == 0
    assert captured['load_env'] == {
        'root': tmp_path,
        'env_file': '.config/env/tools/.env.tools.local',
        'no_env_file': False,
        'use_mcp_auth_token_fallback': True,
    }
    assert captured['lock_status']['environ'] == {
        'DI_EFFECT_YOUTRACK_URL': 'http://localhost:8081',
        'YOUTRACK_MCP_URL': 'http://localhost:8081/mcp',
    }
    assert captured['runtime_probe']['environ'] == {
        'DI_EFFECT_YOUTRACK_URL': 'http://localhost:8081',
        'YOUTRACK_MCP_URL': 'http://localhost:8081/mcp',
    }
    assert captured['runtime_probe']['timeout_seconds'] == 2.0


def test_run_returns_zero_when_not_required(monkeypatch):
    monkeypatch.setattr(module, 'load_work_tracking_env', lambda **_kwargs: ({}, {}))
    monkeypatch.setattr(
        module,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {
            'provider': 'gitlab',
            'allowed_providers': ['gitlab', 'youtrack', 'control_plane'],
            'ready': False,
            'single_master_provider': 'gitlab',
            'control_plane_locked': True,
            'violations': [],
        },
    )
    monkeypatch.setattr(
        module, 'resolve_work_provider_summary', lambda _provider, **_kwargs: 'provider=gitlab'
    )
    code = module._run(
        SimpleNamespace(
            provider='gitlab',
            require_ready=False,
            enforce_single_master=True,
            allow_adapter_mode=False,
            mcp_profile=None,
            json_output=False,
        )
    )
    assert code == 0


def test_run_returns_one_when_required_and_not_ready(monkeypatch):
    monkeypatch.setattr(module, 'load_work_tracking_env', lambda **_kwargs: ({}, {}))
    monkeypatch.setattr(
        module,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {
            'provider': 'gitlab',
            'allowed_providers': ['gitlab'],
            'ready': False,
            'single_master_provider': 'gitlab',
            'control_plane_locked': True,
            'violations': [],
        },
    )
    monkeypatch.setattr(
        module, 'resolve_work_provider_summary', lambda _provider, **_kwargs: 'provider=gitlab'
    )
    code = module._run(
        SimpleNamespace(
            provider='gitlab',
            require_ready=True,
            enforce_single_master=True,
            allow_adapter_mode=False,
            mcp_profile=None,
            json_output=False,
        )
    )
    assert code == 1


def test_run_returns_one_when_runtime_required_and_unreachable(monkeypatch):
    monkeypatch.setattr(module, 'load_work_tracking_env', lambda **_kwargs: ({}, {}))
    monkeypatch.setattr(
        module,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {
            'provider': 'youtrack',
            'allowed_providers': ['youtrack'],
            'ready': True,
            'single_master_provider': 'youtrack',
            'control_plane_locked': True,
            'violations': [],
        },
    )
    monkeypatch.setattr(
        module, 'resolve_work_provider_summary', lambda _provider, **_kwargs: 'provider=youtrack'
    )
    monkeypatch.setattr(
        module,
        'resolve_work_provider_runtime_probe',
        lambda *_args, **_kwargs: {
            'runtime_ready': False,
            'runtime_checked': True,
            'runtime_endpoint': 'http://localhost:8081/mcp',
            'runtime_detail': 'local endpoint refused the connection',
        },
    )
    monkeypatch.setattr(
        module,
        'render_work_provider_runtime_probe_summary',
        lambda payload: str(payload['runtime_detail']),
    )
    code = module._run(
        SimpleNamespace(
            provider='youtrack',
            require_ready=False,
            require_runtime=True,
            runtime_timeout=1.0,
            enforce_single_master=True,
            allow_adapter_mode=False,
            mcp_profile=None,
            json_output=False,
        )
    )
    assert code == 1


def test_run_returns_one_when_control_plane_violates(monkeypatch):
    monkeypatch.setattr(module, 'load_work_tracking_env', lambda **_kwargs: ({}, {}))
    monkeypatch.setattr(
        module,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {
            'provider': 'youtrack',
            'allowed_providers': ['gitlab', 'youtrack'],
            'ready': True,
            'single_master_provider': 'gitlab',
            'control_plane_locked': False,
            'violations': ['provider must match single-master authority'],
        },
    )
    monkeypatch.setattr(
        module, 'resolve_work_provider_summary', lambda _provider, **_kwargs: 'provider=youtrack'
    )
    code = module._run(
        SimpleNamespace(
            provider='youtrack',
            require_ready=False,
            enforce_single_master=True,
            allow_adapter_mode=False,
            mcp_profile=None,
            json_output=False,
        )
    )
    assert code == 1


def test_run_returns_one_when_mcp_profile_provider_mismatch(monkeypatch):
    monkeypatch.setattr(module, 'load_work_tracking_env', lambda **_kwargs: ({}, {}))
    monkeypatch.setattr(
        module,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {
            'provider': 'gitlab',
            'allowed_providers': ['gitlab', 'youtrack'],
            'ready': True,
            'single_master_provider': 'gitlab',
            'control_plane_locked': True,
            'violations': [],
        },
    )
    monkeypatch.setattr(
        module, 'resolve_work_provider_summary', lambda _provider, **_kwargs: 'provider=gitlab'
    )
    monkeypatch.setattr(
        module,
        '_resolve_mcp_profile_compatibility',
        lambda _profile: {
            'mcp_profile': 'agentic-team',
            'profile_work_tracking_provider': 'youtrack',
        },
    )
    code = module._run(
        SimpleNamespace(
            provider='gitlab',
            require_ready=False,
            enforce_single_master=True,
            allow_adapter_mode=False,
            mcp_profile='agentic-team',
            json_output=False,
        )
    )
    assert code == 1
