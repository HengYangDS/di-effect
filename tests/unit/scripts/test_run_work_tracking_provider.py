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
        'resolve_work_provider_status',
        lambda _provider: {
            'provider': 'gitlab',
            'allowed_providers': ['gitlab', 'youtrack', 'decp2'],
            'ready': False,
            'missing_env': ['DI_EFFECT_GITLAB_TOKEN'],
        },
    )
    monkeypatch.setattr(module, 'resolve_work_provider_summary', lambda _provider: 'provider=gitlab')
    code = module._run(
        SimpleNamespace(
            provider='gitlab',
            require_ready=False,
            json_output=False,
        )
    )
    assert code == 0


def test_run_returns_one_when_required_and_not_ready(monkeypatch):
    monkeypatch.setattr(
        module,
        'resolve_work_provider_status',
        lambda _provider: {
            'provider': 'gitlab',
            'allowed_providers': ['gitlab'],
            'ready': False,
            'missing_env': ['DI_EFFECT_GITLAB_TOKEN'],
        },
    )
    monkeypatch.setattr(module, 'resolve_work_provider_summary', lambda _provider: 'provider=gitlab')
    code = module._run(
        SimpleNamespace(
            provider='gitlab',
            require_ready=True,
            json_output=False,
        )
    )
    assert code == 1
