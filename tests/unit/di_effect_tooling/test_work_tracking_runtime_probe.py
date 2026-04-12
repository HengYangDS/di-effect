"""Tests for work-tracking runtime probe helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.work_tracking.runtime_probe as probe_module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_work_provider_runtime_probe_reports_local_youtrack_reachable(monkeypatch):
    attempted = []

    class _Connection(object):
        def close(self):
            return None

    monkeypatch.setattr(
        probe_module.socket,
        'create_connection',
        lambda address, *_args, **_kwargs: attempted.append(address) or _Connection(),
    )
    monkeypatch.setattr(
        probe_module,
        '_load_json_url',
        lambda *_args, **_kwargs: ({'authorization_servers': ['http://localhost:18080/hub']}, 'ok'),
    )

    payload = probe_module.resolve_work_provider_runtime_probe(
        'youtrack',
        environ={'YOUTRACK_MCP_URL': 'http://localhost:18081/mcp'},
        timeout_seconds=0.5,
    )

    assert payload['runtime_check_required'] is True
    assert payload['runtime_checked'] is True
    assert payload['runtime_ready'] is True
    assert payload['runtime_port'] == 18081
    assert payload['runtime_auth_checked'] is True
    assert payload['runtime_auth_ready'] is True
    assert payload['runtime_auth_port'] == 18080
    assert attempted == [('localhost', 18081), ('localhost', 18080)]


def test_resolve_work_provider_runtime_probe_reports_local_youtrack_unreachable(monkeypatch):
    monkeypatch.setattr(
        probe_module.socket,
        'create_connection',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError('Connection refused')),
    )

    payload = probe_module.resolve_work_provider_runtime_probe(
        'youtrack',
        environ={'YOUTRACK_MCP_URL': 'http://localhost:8080/mcp'},
        timeout_seconds=0.5,
    )

    assert payload['runtime_check_required'] is True
    assert payload['runtime_ready'] is False
    assert payload['runtime_detail'] == 'local endpoint refused the connection'


def test_resolve_work_provider_runtime_probe_prefers_canonical_local_port(monkeypatch):
    attempted = []

    class _Connection(object):
        def close(self):
            return None

    monkeypatch.setattr(
        probe_module.socket,
        'create_connection',
        lambda address, *_args, **_kwargs: attempted.append(address) or _Connection(),
    )
    monkeypatch.setattr(
        probe_module,
        '_load_json_url',
        lambda *_args, **_kwargs: ({'authorization_servers': ['http://localhost:8080/hub']}, 'ok'),
    )

    payload = probe_module.resolve_work_provider_runtime_probe(
        'youtrack',
        environ={
            'DI_EFFECT_YOUTRACK_PORT': '8080',
            'YOUTRACK_MCP_URL': 'http://localhost:8081/mcp',
        },
        timeout_seconds=0.5,
    )

    assert payload['runtime_ready'] is True
    assert payload['runtime_endpoint'] == 'http://localhost:8080/mcp'
    assert attempted[0] == ('localhost', 8080)


def test_resolve_work_provider_runtime_probe_skips_non_local_youtrack(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_PORT', '8080')
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_URL', 'http://localhost:8080')
    monkeypatch.setenv('YOUTRACK_MCP_URL', 'http://localhost:8080/mcp')
    monkeypatch.setattr(
        probe_module.socket,
        'create_connection',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('should not probe')),
    )

    payload = probe_module.resolve_work_provider_runtime_probe(
        'youtrack',
        environ={'YOUTRACK_MCP_URL': 'https://youtrack.example.com/mcp'},
        timeout_seconds=0.5,
    )

    assert payload['runtime_check_required'] is False
    assert payload['runtime_checked'] is False
    assert payload['runtime_ready'] is True
    assert payload['runtime_endpoint'] == 'https://youtrack.example.com/mcp'
    assert payload['runtime_host'] == 'youtrack.example.com'
    assert payload['runtime_port'] == 443
    assert payload['runtime_detail'] == 'non-local endpoint not probed'


def test_resolve_work_provider_runtime_probe_reports_local_youtrack_auth_unreachable(
    monkeypatch,
):
    monkeypatch.delenv('YOUTRACK_MCP_AUTH_HEADER', raising=False)
    monkeypatch.delenv('DI_EFFECT_YOUTRACK_TOKEN', raising=False)

    def _create_connection(address, *_args, **_kwargs):
        if address == ('localhost', 8081):
            return type('_Connection', (), {'close': lambda self: None})()
        raise OSError('Connection refused')

    monkeypatch.setattr(probe_module.socket, 'create_connection', _create_connection)
    monkeypatch.setattr(
        probe_module,
        '_load_json_url',
        lambda *_args, **_kwargs: ({'authorization_servers': ['http://localhost:8080/hub']}, 'ok'),
    )

    payload = probe_module.resolve_work_provider_runtime_probe(
        'youtrack',
        environ={'YOUTRACK_MCP_URL': 'http://localhost:8081/mcp'},
        timeout_seconds=0.5,
    )

    assert payload['runtime_ready'] is False
    assert payload['runtime_auth_checked'] is True
    assert payload['runtime_auth_ready'] is False
    assert payload['runtime_auth_endpoint'] == 'http://localhost:8080/hub'
    assert 'auth http://localhost:8080/hub' in payload['runtime_detail']
    assert 'local endpoint refused the connection' in payload['runtime_detail']


def test_resolve_work_provider_runtime_probe_treats_auth_probe_as_advisory_with_direct_bearer(
    monkeypatch,
):
    def _create_connection(address, *_args, **_kwargs):
        if address == ('localhost', 8081):
            return type('_Connection', (), {'close': lambda self: None})()
        raise OSError('Connection refused')

    monkeypatch.setattr(probe_module.socket, 'create_connection', _create_connection)
    monkeypatch.setattr(
        probe_module,
        '_load_json_url',
        lambda *_args, **_kwargs: ({'authorization_servers': ['http://localhost:8080/hub']}, 'ok'),
    )

    payload = probe_module.resolve_work_provider_runtime_probe(
        'youtrack',
        environ={
            'YOUTRACK_MCP_URL': 'http://localhost:8081/mcp',
            'YOUTRACK_MCP_AUTH_HEADER': 'Bearer local-direct-token',
        },
        timeout_seconds=0.5,
    )

    assert payload['runtime_ready'] is True
    assert payload['runtime_auth_checked'] is True
    assert payload['runtime_auth_ready'] is False
    assert payload['runtime_auth_advisory_only'] is True
    assert payload['runtime_auth_endpoint'] == 'http://localhost:8080/hub'
    assert 'direct bearer auth is configured' in payload['runtime_detail']


def test_render_work_provider_runtime_probe_summary_formats_unreachable():
    summary = probe_module.render_work_provider_runtime_probe_summary(
        {
            'runtime_checked': True,
            'runtime_ready': False,
            'runtime_endpoint': 'http://localhost:8080/mcp',
            'runtime_detail': 'local endpoint refused the connection',
        }
    )

    assert 'http://localhost:8080/mcp' in summary
    assert 'unreachable' in summary
