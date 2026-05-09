"""Tests for the package-owned provider-status runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.work_tracking.runtime.status as module
from di_effect_tooling.repo.work_tracking.policy import mcp_profile_for_provider
from tests._namespace import TestNamespace

# ============================================================================
# Test Data
# ============================================================================

GITLAB_PROFILE = mcp_profile_for_provider('gitlab')
RUNTIME_OK = {
    'runtime_ready': True,
    'runtime_checked': False,
    'runtime_endpoint': '',
    'runtime_detail': 'not checked',
}

# ============================================================================
# Private Helpers
# ============================================================================


def _args(**overrides: object) -> object:
    payload = {
        'provider': 'gitlab',
        'require_ready': module.DEFAULTS.require_ready,
        'require_runtime': module.DEFAULTS.require_runtime,
        'runtime_timeout': module.DEFAULTS.runtime_timeout,
        'enforce_single_master': module.DEFAULTS.enforce_single_master,
        'allow_adapter_mode': module.DEFAULTS.allow_adapter_mode,
        'mcp_profile': module.DEFAULTS.mcp_profile,
        'env_file': module.DEFAULTS.env_file,
        'no_env_file': module.DEFAULTS.no_env_file,
        'use_mcp_auth_token_fallback': module.DEFAULTS.use_mcp_auth_token_fallback,
        'json_output': module.DEFAULTS.json_output,
    }
    payload.update(overrides)
    return TestNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_run_passes_loaded_env_to_provider_and_runtime_checks(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}

    def _load_env(**kwargs: object) -> object:
        captured['load_env'] = kwargs
        return (
            {
                'DI_EFFECT_GITLAB_URL': 'https://gitlab.example.com',
                'DI_EFFECT_GITLAB_TOKEN': 'token',
                'DI_EFFECT_GITLAB_PROJECT_ID': '42',
            },
            {'used_mcp_auth_token_fallback': False},
        )

    def _lock_status(provider: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['lock_status'] = {'provider': provider, **kwargs}
        return {
            'provider': 'gitlab',
            'allowed_providers': ['gitlab', 'control_plane'],
            'ready': True,
            'single_master_provider': 'control_plane',
            'control_plane_locked': False,
            'violations': [],
        }

    def _runtime_probe(provider: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['runtime_probe'] = {'provider': provider, **kwargs}
        return {
            'runtime_ready': True,
            'runtime_checked': False,
            'runtime_endpoint': '',
            'runtime_detail': 'provider does not require a local runtime probe',
        }

    monkeypatch.setattr(module, 'load_work_tracking_env', _load_env)
    monkeypatch.setattr(module, 'resolve_control_plane_lock_status', _lock_status)
    monkeypatch.setattr(module, 'resolve_work_provider_runtime_probe', _runtime_probe)

    exit_code = module.run(
        _args(
            provider='gitlab',
            runtime_timeout=2.0,
            env_file='.config/env/tools/.env.tools.local',
            no_env_file=False,
            use_mcp_auth_token_fallback=True,
        ),
        root=tmp_path,
        emit=lambda *_args, **_kwargs: None,
    )

    assert exit_code == 0
    assert captured['load_env'] == {
        'root': tmp_path,
        'env_file': '.config/env/tools/.env.tools.local',
        'no_env_file': False,
        'use_mcp_auth_token_fallback': True,
    }
    assert captured['lock_status']['provider'] == 'gitlab'
    assert captured['lock_status']['environ'] == {
        'DI_EFFECT_GITLAB_URL': 'https://gitlab.example.com',
        'DI_EFFECT_GITLAB_TOKEN': 'token',
        'DI_EFFECT_GITLAB_PROJECT_ID': '42',
    }
    assert captured['runtime_probe']['provider'] == 'gitlab'
    assert captured['runtime_probe']['environ'] == {
        'DI_EFFECT_GITLAB_URL': 'https://gitlab.example.com',
        'DI_EFFECT_GITLAB_TOKEN': 'token',
        'DI_EFFECT_GITLAB_PROJECT_ID': '42',
    }
    assert captured['runtime_probe']['timeout_seconds'] == 2.0


def test_run_returns_zero_when_not_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'load_work_tracking_env', lambda **_kwargs: ({}, {}))
    monkeypatch.setattr(
        module,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {
            'provider': 'gitlab',
            'allowed_providers': ['gitlab', 'control_plane'],
            'ready': False,
            'single_master_provider': 'control_plane',
            'control_plane_locked': False,
            'violations': [],
        },
    )
    monkeypatch.setattr(
        module, 'resolve_work_provider_runtime_probe', lambda *_args, **_kwargs: RUNTIME_OK
    )

    assert module.run(_args(provider='gitlab'), emit=lambda *_args, **_kwargs: None) == 0


def test_run_returns_one_when_required_and_not_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'load_work_tracking_env', lambda **_kwargs: ({}, {}))
    monkeypatch.setattr(
        module,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {
            'provider': 'gitlab',
            'allowed_providers': ['gitlab'],
            'ready': False,
            'single_master_provider': 'control_plane',
            'control_plane_locked': False,
            'violations': [],
        },
    )
    monkeypatch.setattr(
        module, 'resolve_work_provider_runtime_probe', lambda *_args, **_kwargs: RUNTIME_OK
    )

    assert (
        module.run(
            _args(provider='gitlab', require_ready=True),
            emit=lambda *_args, **_kwargs: None,
        )
        == 1
    )


def test_run_returns_one_when_runtime_required_and_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'load_work_tracking_env', lambda **_kwargs: ({}, {}))
    monkeypatch.setattr(
        module,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {
            'provider': 'gitlab',
            'allowed_providers': ['gitlab', 'control_plane'],
            'ready': True,
            'single_master_provider': 'control_plane',
            'control_plane_locked': False,
            'violations': [],
        },
    )
    monkeypatch.setattr(
        module,
        'resolve_work_provider_runtime_probe',
        lambda *_args, **_kwargs: {
            'runtime_ready': False,
            'runtime_checked': True,
            'runtime_endpoint': 'https://gitlab.example.com',
            'runtime_detail': 'remote endpoint refused the connection',
        },
    )

    assert (
        module.run(
            _args(provider='gitlab', require_runtime=True),
            emit=lambda *_args, **_kwargs: None,
        )
        == 1
    )


def test_run_returns_one_when_control_plane_violates(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'load_work_tracking_env', lambda **_kwargs: ({}, {}))
    monkeypatch.setattr(
        module,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {
            'provider': 'gitlab',
            'allowed_providers': ['gitlab', 'control_plane'],
            'ready': True,
            'single_master_provider': 'control_plane',
            'control_plane_locked': False,
            'violations': ['provider must match single-master authority'],
        },
    )
    monkeypatch.setattr(
        module, 'resolve_work_provider_runtime_probe', lambda *_args, **_kwargs: RUNTIME_OK
    )

    assert (
        module.run(
            _args(provider='gitlab'),
            emit=lambda *_args, **_kwargs: None,
        )
        == 1
    )


def test_run_returns_one_when_mcp_profile_provider_mismatch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'load_work_tracking_env', lambda **_kwargs: ({}, {}))
    monkeypatch.setattr(
        module,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {
            'provider': 'gitlab',
            'allowed_providers': ['gitlab', 'control_plane'],
            'ready': True,
            'single_master_provider': 'control_plane',
            'control_plane_locked': False,
            'violations': [],
        },
    )
    monkeypatch.setattr(
        module, 'resolve_work_provider_runtime_probe', lambda *_args, **_kwargs: RUNTIME_OK
    )
    monkeypatch.setattr(
        module,
        '_resolve_mcp_profile_compatibility',
        lambda _profile, _root: {
            'mcp_profile': GITLAB_PROFILE,
            'profile_work_tracking_provider': 'control_plane',
        },
    )

    assert (
        module.run(
            _args(provider='gitlab', mcp_profile=GITLAB_PROFILE),
            emit=lambda *_args, **_kwargs: None,
            root=Path(),
        )
        == 1
    )
