"""DolphinDB adapter helpers for di-effect."""

from contextlib import contextmanager
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional
from typing import Tuple

from typing_extensions import Protocol

from di_effect_compat.patches import frozen
from di_effect_core.di import di
from di_effect_core.markers import Inject
from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.normalize import normalize_optional_str
from di_effect_core.optional import optional
from di_effect_db.sessions import ResourcePool
from di_effect_db.sessions import _normalize_keepalive
from di_effect_db.sessions import _normalize_pool_size

__all__ = [
    'DdbConfig',
    'DdbPoolConfig',
    'DolphinDbClient',
    'DolphinDbPooledClient',
    'DolphinDbSession',
    'DolphinDbSessionPool',
    'create_dolphindb_session',
    'dolphindb_client',
    'dolphindb_pool',
    'dolphindb_pooled_client',
    'run_dolphindb_script',
]

_SCRIPT_ENCODING = 'utf-8'
DOLPHINDB = optional('dolphindb')


class DolphinDbClient(Protocol):
    """Minimal DolphinDB client protocol."""

    def run_script(self, script_path: str, params: Mapping[str, object]) -> object:
        """Run a DolphinDB script."""


@frozen
class DdbConfig:
    """DolphinDB connection configuration."""

    url: str
    user: Optional[str] = None
    password: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        object.__setattr__(self, 'url', normalize_non_empty_str(self.url, field='url'))
        object.__setattr__(self, 'user', normalize_optional_str(self.user, field='user'))
        object.__setattr__(self, 'password', normalize_optional_str(self.password, field='password'))


def _resolve_session_factory(module: object):
    for name in ('session', 'Session'):
        factory = getattr(module, name, None)
        if callable(factory):
            return factory
    raise AttributeError('dolphindb session factory not found')


def _connect_session(
    session: Any,
    url: str,
    user: Optional[str],
    password: Optional[str],
) -> None:
    connector = getattr(session, 'connect', None)
    if not callable(connector):
        return
    host, port = _split_host_port(url)
    if port is not None:
        if user is None and password is None:
            connector(host, port)
            return
        connector(host, port, user, password)
        return
    if user is None and password is None:
        connector(url)
        return
    try:
        connector(url, user, password)
    except TypeError:
        connector(url)


def _split_host_port(url: str) -> Tuple[str, Optional[int]]:
    stripped = url
    if '://' in url:
        stripped = url.split('://', 1)[1]
    if ':' not in stripped:
        return url, None
    host, port_raw = stripped.rsplit(':', 1)
    if not port_raw.isdigit():
        return url, None
    return host, int(port_raw)




def create_dolphindb_session(
    url: str,
    user: Optional[str] = None,
    password: Optional[str] = None,
    *,
    dolphindb_module: Optional[object] = None,
) -> Any:
    """Create a DolphinDB session using the optional dependency."""
    url = normalize_non_empty_str(url, field='url')
    module = dolphindb_module or DOLPHINDB.require('dolphindb')
    session_factory = _resolve_session_factory(module)
    session = session_factory()
    _connect_session(session, url, user, password)
    return session


def _call_with_params(handler, arg: object, params: Mapping[str, object]) -> object:
    if not params:
        return handler(arg)
    try:
        return handler(arg, params)
    except TypeError:
        return handler(arg)


def _resolve_run_file(session: Any):
    for name in ('runFile', 'run_file', 'run_script'):
        handler = getattr(session, name, None)
        if callable(handler):
            return handler
    return None


def _resolve_run_inline(session: Any):
    for name in ('run', 'execute'):
        handler = getattr(session, name, None)
        if callable(handler):
            return handler
    return None


def run_dolphindb_script(
    session: Any,
    script_path: str,
    params: Optional[Mapping[str, object]] = None,
) -> object:
    """Execute a DolphinDB script from a file path."""
    script_path = normalize_non_empty_str(script_path, field='script_path')
    params = dict(params or {})
    run_file = _resolve_run_file(session)
    if run_file is not None:
        return _call_with_params(run_file, script_path, params)
    script = Path(script_path).read_text(encoding=_SCRIPT_ENCODING)
    run_inline = _resolve_run_inline(session)
    if run_inline is None:
        raise AttributeError('dolphindb session run method not found')
    return _call_with_params(run_inline, script, params)


class DolphinDbSession:
    """DolphinDB session wrapper implementing DolphinDbClient."""

    def __init__(
        self,
        url: str,
        user: Optional[str] = None,
        password: Optional[str] = None,
        *,
        session: Optional[Any] = None,
        dolphindb_module: Optional[object] = None,
    ) -> None:
        self._url = normalize_non_empty_str(url, field='url')
        self._user = normalize_optional_str(user, field='user')
        self._password = normalize_optional_str(password, field='password')
        if session is None:
            session = create_dolphindb_session(
                self._url,
                self._user,
                self._password,
                dolphindb_module=dolphindb_module,
            )
        self._session = session

    def run_script(self, script_path: str, params: Mapping[str, object]) -> object:
        return run_dolphindb_script(self._session, script_path, params)


@frozen
class DdbPoolConfig:
    """DolphinDB pool configuration."""

    url: str
    user: Optional[str] = None
    password: Optional[str] = None
    pool_size: int = 5
    keepalive_s: float = 0.0

    def __attrs_post_init__(self) -> None:
        object.__setattr__(self, 'url', normalize_non_empty_str(self.url, field='url'))
        object.__setattr__(self, 'user', normalize_optional_str(self.user, field='user'))
        object.__setattr__(self, 'password', normalize_optional_str(self.password, field='password'))
        object.__setattr__(self, 'pool_size', _normalize_pool_size(self.pool_size, field='pool_size'))
        object.__setattr__(self, 'keepalive_s', _normalize_keepalive(self.keepalive_s, field='keepalive_s'))


class DolphinDbSessionPool:
    """Simple session pool for DolphinDB."""

    def __init__(
        self,
        url: str,
        user: Optional[str] = None,
        password: Optional[str] = None,
        *,
        max_size: int = 5,
        keepalive_s: float = 0.0,
        session_factory: Optional[Callable[[], Any]] = None,
        dolphindb_module: Optional[object] = None,
    ) -> None:
        self._url = normalize_non_empty_str(url, field='url')
        self._user = normalize_optional_str(user, field='user')
        self._password = normalize_optional_str(password, field='password')
        self._max_size = _normalize_pool_size(max_size, field='max_size')
        self._keepalive_s = _normalize_keepalive(keepalive_s, field='keepalive_s')
        self._session_factory = session_factory or (
            lambda: create_dolphindb_session(
                self._url,
                self._user,
                self._password,
                dolphindb_module=dolphindb_module,
            )
        )
        self._pool = ResourcePool(
            self._session_factory,
            max_size=self._max_size,
            keepalive_s=self._keepalive_s,
        )

    @property
    def max_size(self) -> int:
        return self._pool.max_size

    @property
    def keepalive_s(self) -> float:
        return self._pool.keepalive_s

    def acquire(self, *, timeout: Optional[float] = None) -> Any:
        return self._pool.acquire(timeout=timeout)

    def release(self, session: Any) -> None:
        self._pool.release(session)

    def close(self) -> None:
        self._pool.close()

    @contextmanager
    def session_scope(self, *, timeout: Optional[float] = None) -> Iterator[Any]:
        with self._pool.resource_scope(timeout=timeout) as session:
            yield session


class DolphinDbPooledClient:
    """DolphinDB client backed by a session pool."""

    def __init__(self, pool: DolphinDbSessionPool) -> None:
        self._pool = pool

    def run_script(self, script_path: str, params: Mapping[str, object]) -> object:
        session = self._pool.acquire()
        try:
            return run_dolphindb_script(session, script_path, params)
        finally:
            self._pool.release(session)


@di.pure
def dolphindb_client(configuration: Inject[DdbConfig]) -> DolphinDbClient:
    """Build a DolphinDbClient from configuration."""
    return DolphinDbSession(configuration.url, configuration.user, configuration.password)


@di.pure
def dolphindb_pool(configuration: Inject[DdbPoolConfig]) -> DolphinDbSessionPool:
    """Build a DolphinDB session pool from configuration."""
    return DolphinDbSessionPool(
        configuration.url,
        configuration.user,
        configuration.password,
        max_size=configuration.pool_size,
        keepalive_s=configuration.keepalive_s,
    )


@di.pure
def dolphindb_pooled_client(pool: Inject[DolphinDbSessionPool]) -> DolphinDbClient:
    """Build a DolphinDbClient backed by a session pool."""
    return DolphinDbPooledClient(pool)
