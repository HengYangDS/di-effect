"""Tests for di_effect_tooling.mcp.runtime.work_provider_probe."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.mcp.runtime.work_provider_probe as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_work_provider_runtime_probe_delegates_to_runtime_probe(monkeypatch):
    captured = {}

    def _fake_resolve(provider=None, *, environ=None, timeout_seconds=1.0):  # noqa: ANN001
        captured['provider'] = provider
        captured['environ'] = environ
        captured['timeout_seconds'] = timeout_seconds
        return {'provider': provider, 'ok': True}

    monkeypatch.setattr(
        module.runtime_probe,
        'resolve_work_provider_runtime_probe',
        _fake_resolve,
    )

    payload = module.resolve_work_provider_runtime_probe(
        'youtrack',
        environ={'DI_EFFECT_YOUTRACK_URL': 'http://localhost:8080'},
        timeout_seconds=3.5,
    )

    assert payload == {'provider': 'youtrack', 'ok': True}
    assert captured == {
        'provider': 'youtrack',
        'environ': {'DI_EFFECT_YOUTRACK_URL': 'http://localhost:8080'},
        'timeout_seconds': 3.5,
    }


def test_render_work_provider_runtime_probe_summary_delegates_to_runtime_probe(monkeypatch):
    monkeypatch.setattr(
        module.runtime_probe,
        'render_work_provider_runtime_probe_summary',
        lambda payload: 'summary:{0}'.format(payload['provider']),
    )

    summary = module.render_work_provider_runtime_probe_summary({'provider': 'youtrack'})

    assert summary == 'summary:youtrack'
