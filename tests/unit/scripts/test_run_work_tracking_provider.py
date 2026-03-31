"""Tests for scripts.run.run_work_tracking_provider."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.run import run_work_tracking_provider as module

# ============================================================================
# Tests
# ============================================================================


def test_run_returns_zero_when_not_required(monkeypatch):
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
        module, 'resolve_work_provider_summary', lambda _provider: 'provider=gitlab'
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
        module, 'resolve_work_provider_summary', lambda _provider: 'provider=gitlab'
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
        module, 'resolve_work_provider_summary', lambda _provider: 'provider=youtrack'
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
        module, 'resolve_work_provider_summary', lambda _provider: 'provider=youtrack'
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
        module, 'resolve_work_provider_summary', lambda _provider: 'provider=gitlab'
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
