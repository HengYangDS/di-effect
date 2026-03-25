"""Port-wait tests for scripts.ops.bootstrap_agentic_team_workspace."""

# ============================================================================
# Imports
# ============================================================================

from scripts.ops import bootstrap_agentic_team_workspace as module

# ============================================================================
# Helpers
# ============================================================================


class _SocketHandle:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


# ============================================================================
# Tests
# ============================================================================


def test_wait_for_port_uses_create_connection_for_ipv6(monkeypatch):
    captured = {}

    def _fake_create_connection(address, timeout):  # noqa: ANN001
        captured['address'] = address
        captured['timeout'] = timeout
        return _SocketHandle()

    monkeypatch.setattr(module.socket, 'create_connection', _fake_create_connection)
    assert module._wait_for_port('::1', 8081, 1) is True  # noqa: SLF001
    assert captured == {'address': ('::1', 8081), 'timeout': 1.0}


def test_wait_for_port_retries_until_timeout(monkeypatch):
    attempts = {'count': 0}
    timeline = iter((0.0, 0.0, 0.6, 1.2))

    def _fake_create_connection(address, timeout):  # noqa: ANN001, ARG001
        attempts['count'] += 1
        raise OSError('refused')

    monkeypatch.setattr(module.socket, 'create_connection', _fake_create_connection)
    monkeypatch.setattr(module.time, 'time', lambda: next(timeline))
    monkeypatch.setattr(module.time, 'sleep', lambda *_args, **_kwargs: None)

    assert module._wait_for_port('localhost', 8081, 1) is False  # noqa: SLF001
    assert attempts['count'] == 2
