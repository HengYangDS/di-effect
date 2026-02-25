"""Tests for DolphinDB adapter helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional

import pytest

from di_effect_db.dolphindb import client as client_module
from di_effect_db.dolphindb.client import DolphinDbSession
from di_effect_db.dolphindb.client import create_dolphindb_session
from di_effect_db.dolphindb.client import run_dolphindb_script
from di_effect_db.dolphindb.config import DdbConfig
from di_effect_db.dolphindb.config import DdbPoolConfig
from di_effect_db.dolphindb.pool import DolphinDbPooledClient
from di_effect_db.dolphindb.pool import DolphinDbSessionPool
from di_effect_db.dolphindb.providers import dolphindb_pooled_client
from di_effect_db.script_paths import build_ddb_script_path
from di_effect_db.sessions import pool as pool_module
from di_effect_stdlib.resources import resolve_resource_path

# ============================================================================
# Helpers
# ============================================================================


class _DummySession:
    def __init__(self) -> None:
        self.connected = None
        self.calls = []

    def connect(self, *args: Any) -> None:
        self.connected = args

    def run(self, script: str, params: Optional[Mapping[str, object]] = None) -> str:
        self.calls.append(('run', script, params))
        return 'ok'


class _UrlOnlySession:
    def __init__(self) -> None:
        self.connected = None

    def connect(self, url: str) -> None:
        self.connected = url


class _DummyModule:
    def __init__(self, session: Any) -> None:
        self._session = session

    def session(self) -> Any:
        return self._session


class _RunFileSession:
    def __init__(self) -> None:
        self.calls = []

    def runFile(self, path: str, params: Optional[Mapping[str, object]] = None) -> str:  # noqa: N802
        self.calls.append(('runFile', path, params))
        return 'ok'


class _RunFileNoParamsSession:
    def __init__(self) -> None:
        self.calls = []

    def runFile(self, path: str) -> str:  # noqa: N802
        self.calls.append(('runFile', path))
        return 'ok'


class _NoRunSession:
    pass


class _NoConnectSession:
    pass


class _HostPortSession:
    def __init__(self) -> None:
        self.connected = None

    def connect(self, host: str, port: int) -> None:
        self.connected = (host, port)


class _UrlSession:
    def __init__(self) -> None:
        self.connected = None

    def connect(self, url: str) -> None:
        self.connected = url


class _UrlCredSession:
    def __init__(self) -> None:
        self.connected = None

    def connect(self, url: str, user: str, password: str) -> None:
        self.connected = (url, user, password)


# ============================================================================
# Tests
# ============================================================================


def test_create_dolphindb_session_connects_with_credentials():
    session = _DummySession()
    module = _DummyModule(session)
    result = create_dolphindb_session(
        'ddb://localhost',
        user='user',
        password='pass',
        dolphindb_module=module,
    )
    assert result is session
    assert session.connected == ('ddb://localhost', 'user', 'pass')


def test_create_dolphindb_session_handles_missing_connect():
    session = _NoConnectSession()
    module = _DummyModule(session)
    result = create_dolphindb_session('ddb://localhost', dolphindb_module=module)
    assert result is session


def test_create_dolphindb_session_handles_host_port_without_credentials():
    session = _HostPortSession()
    module = _DummyModule(session)
    result = create_dolphindb_session('ddb://localhost:8848', dolphindb_module=module)
    assert result is session
    assert session.connected == ('localhost', 8848)


def test_create_dolphindb_session_handles_url_without_credentials():
    session = _UrlSession()
    module = _DummyModule(session)
    result = create_dolphindb_session('ddb://localhost', dolphindb_module=module)
    assert result is session
    assert session.connected == 'ddb://localhost'


def test_create_dolphindb_session_rejects_missing_factory():
    class _MissingFactoryModule:
        session = None

    with pytest.raises(AttributeError):
        create_dolphindb_session('ddb://localhost', dolphindb_module=_MissingFactoryModule())


def test_create_dolphindb_session_keeps_non_numeric_port():
    session = _UrlCredSession()
    module = _DummyModule(session)
    result = create_dolphindb_session(
        'ddb://localhost:abc',
        user='user',
        password='pass',
        dolphindb_module=module,
    )
    assert result is session
    assert session.connected == ('ddb://localhost:abc', 'user', 'pass')


def test_create_dolphindb_session_parses_host_and_port():
    session = _DummySession()
    module = _DummyModule(session)
    result = create_dolphindb_session(
        'ddb://localhost:8848',
        user='user',
        password='pass',
        dolphindb_module=module,
    )
    assert result is session
    assert session.connected == ('localhost', 8848, 'user', 'pass')


def test_create_dolphindb_session_falls_back_to_url_only():
    session = _UrlOnlySession()
    module = _DummyModule(session)
    result = create_dolphindb_session(
        'ddb://localhost',
        user='user',
        password='pass',
        dolphindb_module=module,
    )
    assert result is session
    assert session.connected == 'ddb://localhost'


def test_run_dolphindb_script_prefers_run_file():
    session = _RunFileSession()
    script_path = build_ddb_script_path('derive_orders.dos')
    resolved_path = str(resolve_resource_path(script_path, resource_type='ddb'))
    result = run_dolphindb_script(session, script_path, {'src': 'orders'})
    assert result == 'ok'
    assert session.calls == [('runFile', resolved_path, {'src': 'orders'})]


def test_run_dolphindb_script_handles_params_fallback():
    session = _RunFileNoParamsSession()
    script_path = build_ddb_script_path('derive_orders.dos')
    resolved_path = str(resolve_resource_path(script_path, resource_type='ddb'))
    result = run_dolphindb_script(session, script_path, {'src': 'orders'})
    assert result == 'ok'
    assert session.calls == [('runFile', resolved_path)]


def test_run_dolphindb_script_handles_empty_params():
    session = _RunFileNoParamsSession()
    script_path = build_ddb_script_path('derive_orders.dos')
    resolved_path = str(resolve_resource_path(script_path, resource_type='ddb'))
    result = run_dolphindb_script(session, script_path, {})
    assert result == 'ok'
    assert session.calls == [('runFile', resolved_path)]


def test_run_dolphindb_script_uses_run_inline(tmp_path):
    session = _DummySession()
    script_path = tmp_path / 'derive.dos'
    script_path.write_text('1 + 1', encoding='utf-8')
    result = run_dolphindb_script(session, str(script_path), {'k': 1})
    assert result == 'ok'
    assert session.calls
    assert session.calls[0][0] == 'run'
    assert session.calls[0][1] == '1 + 1'


def test_run_dolphindb_script_requires_run_handler(tmp_path):
    session = _NoRunSession()
    script_path = tmp_path / 'derive.dos'
    script_path.write_text('1 + 1', encoding='utf-8')
    with pytest.raises(AttributeError):
        run_dolphindb_script(session, str(script_path))


def test_run_dolphindb_script_requires_result(tmp_path):
    class _RunFileNone:
        def runFile(self, _path, _params=None):  # noqa: N802
            return None

    session = _RunFileNone()
    script_path = tmp_path / 'derive.dos'
    script_path.write_text('1 + 1', encoding='utf-8')
    with pytest.raises(RuntimeError, match='did not return a result'):
        run_dolphindb_script(session, str(script_path), {'k': 1})


def test_run_dolphindb_script_inline_requires_result(tmp_path):
    class _RunInlineNone:
        def run(self, _script, _params=None):
            return None

    session = _RunInlineNone()
    script_path = tmp_path / 'derive.dos'
    script_path.write_text('1 + 1', encoding='utf-8')
    with pytest.raises(RuntimeError, match='did not return a result'):
        run_dolphindb_script(session, str(script_path), {'k': 1})


def test_dolphindb_pool_reuses_sessions():
    created = []

    def factory():
        session = _DummySession()
        created.append(session)
        return session

    pool = DolphinDbSessionPool('ddb://localhost', session_factory=factory, max_size=2)
    first = pool.acquire()
    pool.release(first)
    second = pool.acquire()
    assert second is first
    pool.release(second)
    assert len(created) == 1


def test_dolphindb_pool_refreshes_after_keepalive(monkeypatch):
    now = [0.0]
    monkeypatch.setattr(pool_module, '_now', lambda: now[0])

    created = []

    def factory():
        session = _DummySession()
        created.append(session)
        return session

    pool = DolphinDbSessionPool(
        'ddb://localhost',
        session_factory=factory,
        max_size=1,
        keepalive_s=1.0,
    )
    first = pool.acquire()
    pool.release(first)
    now[0] = 2.0
    second = pool.acquire()
    assert second is not first
    pool.release(second)
    assert len(created) == 2


def test_dolphindb_pooled_client_runs_script():
    session = _RunFileSession()

    def factory():
        return session

    pool = DolphinDbSessionPool('ddb://localhost', session_factory=factory, max_size=1)
    client = DolphinDbPooledClient(pool)
    script_path = build_ddb_script_path('derive_orders.dos')
    resolved_path = str(resolve_resource_path(script_path, resource_type='ddb'))
    result = client.run_script(script_path, {'src': 'orders'})
    assert result == 'ok'
    assert session.calls == [('runFile', resolved_path, {'src': 'orders'})]


def test_dolphindb_session_wrapper_runs_script():
    session = _RunFileSession()
    wrapper = DolphinDbSession('ddb://localhost', session=session)
    script_path = build_ddb_script_path('derive_orders.dos')
    resolved_path = str(resolve_resource_path(script_path, resource_type='ddb'))
    result = wrapper.run_script(script_path, {'k': 1})
    assert result == 'ok'
    assert session.calls == [('runFile', resolved_path, {'k': 1})]


def test_dolphindb_session_wrapper_run_inline_requires_result():
    class _RunNone:
        def run(self, _script, _params=None):
            return None

    wrapper = DolphinDbSession('ddb://localhost', session=_RunNone())
    with pytest.raises(RuntimeError, match='did not return a result'):
        wrapper.run_inline('1 + 1')


def test_dolphindb_session_wrapper_run_inline():
    class _RunOk:
        def run(self, _script, _params=None):
            return 'ok'

    wrapper = DolphinDbSession('ddb://localhost', session=_RunOk())
    assert wrapper.run_inline('1 + 1') == 'ok'


def test_split_host_port_strips_scheme():
    host, port = client_module._split_host_port('ddb://localhost:8848')
    assert host == 'localhost'
    assert port == 8848


def test_split_host_port_no_port():
    host, port = client_module._split_host_port('localhost')
    assert host == 'localhost'
    assert port is None


def test_dolphindb_pool_properties_and_session_scope():
    def factory():
        return _DummySession()

    pool = DolphinDbSessionPool(
        'ddb://localhost', session_factory=factory, max_size=2, keepalive_s=0.5
    )
    assert pool.max_size == 2
    assert pool.keepalive_s == 0.5
    with pool.session_scope() as session:
        assert isinstance(session, _DummySession)
    pool.close()


def test_dolphindb_configs_normalize():
    config = DdbConfig(url=' ddb://localhost ', user=' user ', password=' pass ')
    assert config.url == 'ddb://localhost'
    assert config.user == 'user'
    assert config.password == 'pass'

    pool_config = DdbPoolConfig(
        url=' ddb://localhost ',
        user=' user ',
        password=' pass ',
        pool_size=3,
        keepalive_s=1,
    )
    assert pool_config.url == 'ddb://localhost'
    assert pool_config.user == 'user'
    assert pool_config.password == 'pass'
    assert pool_config.pool_size == 3
    assert pool_config.keepalive_s == 1.0


def test_dolphindb_pooled_client_provider():
    pool = DolphinDbSessionPool('ddb://localhost', session_factory=_DummySession, max_size=1)
    from di_effect_core.injector.core import Injector

    injector = Injector()
    result = injector.run(dolphindb_pooled_client, pool=pool)
    client = result.unwrap()
    assert isinstance(client, DolphinDbPooledClient)
