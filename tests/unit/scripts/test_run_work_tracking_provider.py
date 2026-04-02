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
            'runtime_endpoint': 'http://localhost:8080/mcp',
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


def test_run_uses_shared_work_tracking_env_for_status_summary_and_runtime(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    captured = {}

    def _fake_load_env(
        *, root, env_file, no_env_file, use_mcp_auth_token_fallback, source_env=None
    ):  # noqa: ANN001
        _ = source_env
        captured['loader'] = {
            'root': root,
            'env_file': env_file,
            'no_env_file': no_env_file,
            'use_mcp_auth_token_fallback': use_mcp_auth_token_fallback,
        }
        return (
            {
                'DI_EFFECT_YOUTRACK_URL': 'http://localhost:8080',
                'DI_EFFECT_YOUTRACK_TOKEN': 'token',
                'DI_EFFECT_YOUTRACK_PROJECT': 'PROJ',
                'YOUTRACK_MCP_URL': 'http://localhost:8080/mcp',
            },
            {'token_fallback_applied': False, 'url_fallback_applied': False},
        )

    def _fake_lock_status(provider, **kwargs):  # noqa: ANN001
        captured['lock_provider'] = provider
        captured['lock_environ'] = dict(kwargs.get('environ') or {})
        return {
            'provider': 'youtrack',
            'allowed_providers': ['gitlab', 'youtrack', 'control_plane'],
            'ready': True,
            'single_master_provider': 'youtrack',
            'control_plane_locked': True,
            'violations': [],
        }

    def _fake_summary(provider, **kwargs):  # noqa: ANN001
        captured['summary_provider'] = provider
        captured['summary_environ'] = dict(kwargs.get('environ') or {})
        return 'provider=youtrack ready=yes'

    def _fake_runtime_probe(provider, **kwargs):  # noqa: ANN001
        captured['probe_provider'] = provider
        captured['probe_environ'] = dict(kwargs.get('environ') or {})
        return {
            'runtime_ready': True,
            'runtime_checked': True,
            'runtime_endpoint': 'http://localhost:8080/mcp',
            'runtime_detail': 'local endpoint is reachable',
        }

    monkeypatch.setattr(module, 'load_work_tracking_env', _fake_load_env)
    monkeypatch.setattr(module, 'resolve_control_plane_lock_status', _fake_lock_status)
    monkeypatch.setattr(module, 'resolve_work_provider_summary', _fake_summary)
    monkeypatch.setattr(module, 'resolve_work_provider_runtime_probe', _fake_runtime_probe)
    monkeypatch.setattr(
        module,
        'render_work_provider_runtime_probe_summary',
        lambda payload: str(payload['runtime_detail']),
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(
        SimpleNamespace(
            provider='youtrack',
            require_ready=True,
            require_runtime=True,
            runtime_timeout=1.0,
            enforce_single_master=True,
            allow_adapter_mode=False,
            mcp_profile=None,
            env_file='.env.test',
            no_env_file=False,
            use_mcp_auth_token_fallback=True,
            json_output=False,
        )
    )

    assert code == 0
    assert captured['loader'] == {
        'root': tmp_path,
        'env_file': '.env.test',
        'no_env_file': False,
        'use_mcp_auth_token_fallback': True,
    }
    assert captured['lock_provider'] == 'youtrack'
    assert captured['summary_provider'] == 'youtrack'
    assert captured['probe_provider'] == 'youtrack'
    assert captured['lock_environ']['DI_EFFECT_YOUTRACK_TOKEN'] == 'token'
    assert captured['summary_environ']['DI_EFFECT_YOUTRACK_PROJECT'] == 'PROJ'
    assert captured['probe_environ']['YOUTRACK_MCP_URL'] == 'http://localhost:8080/mcp'
