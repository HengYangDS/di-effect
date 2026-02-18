"""DolphinDB adapter helpers for di-effect.

Responsibility: Adapt dolphinDB adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union

from typing_extensions import Protocol

from di_effect_compat.attrs import frozen
from di_effect_core.markers.injection import Inject
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_core.optional.core import optional
from di_effect_core.runtime.di import di
from di_effect_db.sessions.pool import ResourcePool
from di_effect_db.sessions.pool import _normalize_keepalive
from di_effect_db.sessions.pool import _normalize_pool_size

# ============================================================================
# Dependency Guard
# ============================================================================

_DOLPHINDB = optional('dolphindb')

# ============================================================================
# Exports
# ============================================================================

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

# ============================================================================
# Protocols
# ============================================================================


class DolphinDbClient(Protocol):
    """Minimal DolphinDB client protocol."""

    def run_script(self, script_path: str, params: Mapping[str, object]) -> object:
        """Run a DolphinDB script."""


# ============================================================================
# Public API
# ============================================================================


@frozen
class DdbConfig:
    """DolphinDB connection configuration."""

    url: str
    user: Optional[str] = None
    password: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        object.__setattr__(self, 'url', normalize_non_empty_str(self.url, field='url'))
        object.__setattr__(self, 'user', normalize_optional_str(self.user, field='user'))
        object.__setattr__(
            self,
            'password',
            normalize_optional_str(self.password, field='password'),
        )


def create_dolphindb_session(
    config: Union[DdbConfig, str],
    *,
    module: Optional[object] = None,
    session_factory: Optional[Callable[[object], object]] = None,
    connect: Optional[Callable[..., Any]] = None,
    user: Optional[str] = None,
    password: Optional[str] = None,
    dolphindb_module: Optional[object] = None,
) -> Any:
    resolved_module = module or dolphindb_module or _DOLPHINDB.require('create_dolphindb_session')
    if isinstance(config, str):
        resolved_config = DdbConfig(config, user=user, password=password)
    elif user is not None or password is not None:
        resolved_config = DdbConfig(
            config.url,
            user=user if user is not None else config.user,
            password=password if password is not None else config.password,
        )
    else:
        resolved_config = config
    factory = session_factory or _resolve_session_factory(resolved_module)
    session = factory()
    _connect_session(
        session,
        resolved_config.url,
        resolved_config.user,
        resolved_config.password,
        connect=connect,
    )
    return session


def run_dolphindb_script(
    session: Any,
    script_path: str,
    params: Optional[Mapping[str, object]] = None,
) -> object:
    """Execute a DolphinDB script on an existing session."""
    params = params or {}
    try:
        run_file = _resolve_run_file(session)
    except AttributeError as exc:
        run_inline = _resolve_run_inline(session)
        with open(script_path, 'r', encoding='utf-8') as handle:
            script = handle.read()
        payload = _call_with_params(run_inline, script, params)
        if payload is not None:
            return payload
        raise RuntimeError('DolphinDB did not return a result') from exc
    payload = _call_with_params(run_file, script_path, params)
    if payload is not None:
        return payload
    raise RuntimeError('DolphinDB did not return a result')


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
                user=self._user,
                password=self._password,
                dolphindb_module=dolphindb_module,
            )
        self.session = session

    def run_script(
        self,
        script_path: str,
        params: Optional[Mapping[str, object]] = None,
    ) -> object:
        return run_dolphindb_script(self.session, script_path, params=params)

    def run_inline(
        self,
        script: str,
        params: Optional[Mapping[str, object]] = None,
    ) -> object:
        run_inline = _resolve_run_inline(self.session)
        payload = _call_with_params(run_inline, script, params or {})
        if payload is not None:
            return payload
        raise RuntimeError('DolphinDB did not return a result')


@frozen
class DdbPoolConfig:
    """Configuration for a DolphinDB session pool."""

    url: str
    user: Optional[str] = None
    password: Optional[str] = None
    pool_size: int = 5
    keepalive_s: Optional[float] = None

    def __attrs_post_init__(self) -> None:
        object.__setattr__(self, 'url', normalize_non_empty_str(self.url, field='url'))
        object.__setattr__(self, 'user', normalize_optional_str(self.user, field='user'))
        object.__setattr__(
            self,
            'password',
            normalize_optional_str(self.password, field='password'),
        )
        object.__setattr__(
            self,
            'pool_size',
            _normalize_pool_size(self.pool_size, field='pool_size'),
        )
        object.__setattr__(
            self,
            'keepalive_s',
            _normalize_keepalive(self.keepalive_s, field='keepalive_s'),
        )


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
        self._session_factory = session_factory
        self._dolphindb_module = dolphindb_module
        self._pool = ResourcePool(
            self._create_session,
            max_size=self._max_size,
            keepalive_s=self._keepalive_s,
        )

    @property
    def max_size(self) -> int:
        return self._max_size

    @property
    def keepalive_s(self) -> float:
        return self._keepalive_s

    def _create_session(self) -> Any:
        if self._session_factory is not None:
            return self._session_factory()
        return create_dolphindb_session(
            self._url,
            user=self._user,
            password=self._password,
            dolphindb_module=self._dolphindb_module,
        )

    def acquire(self, *, timeout: Optional[float] = None) -> Any:
        return self._pool.acquire(timeout=timeout)

    def release(self, session: Any) -> None:
        self._pool.release(session)

    def close(self) -> None:
        self._pool.close()

    @contextmanager
    def session_scope(self, *, timeout: Optional[float] = None) -> Iterator[Any]:
        session = self._pool.acquire(timeout=timeout)
        try:
            yield session
        finally:
            self._pool.release(session)


@frozen
class DolphinDbPooledClient:
    """DolphinDB client backed by a session pool."""

    pool: DolphinDbSessionPool

    def run_script(self, script_path: str, params: Mapping[str, object]) -> object:
        with self.pool.session_scope() as session:
            return run_dolphindb_script(session, script_path, params)


@di.pure
def dolphindb_client(configuration: Inject[DdbConfig]) -> DolphinDbClient:
    return DolphinDbSession(
        configuration.url,
        user=configuration.user,
        password=configuration.password,
    )


@di.pure
def dolphindb_pool(configuration: Inject[DdbPoolConfig]) -> DolphinDbSessionPool:
    return DolphinDbSessionPool(
        configuration.url,
        user=configuration.user,
        password=configuration.password,
        max_size=configuration.pool_size,
        keepalive_s=configuration.keepalive_s or 0.0,
    )


@di.pure
def dolphindb_pooled_client(pool: Inject[DolphinDbSessionPool]) -> DolphinDbClient:
    return DolphinDbPooledClient(pool)


# ============================================================================
# Private Helpers
# ============================================================================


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
    *,
    connect: Optional[Callable[..., Any]] = None,
) -> None:
    connector = connect or getattr(session, 'connect', None)
    if not callable(connector):
        return
    host, port = _split_host_port(url)
    if port is not None:
        try:
            connector(host, port, user, password)
        except TypeError:
            connector(host, port)
    else:
        try:
            connector(url, user, password)
        except TypeError:
            connector(url)


def _split_host_port(url: str) -> Tuple[str, Optional[int]]:
    normalized = url
    if '://' in normalized:
        normalized = normalized.split('://', 1)[1]
    parts = normalized.split(':')
    if len(parts) == 1:
        return normalized, None
    host = ':'.join(parts[:-1])
    try:
        port = int(parts[-1])
    except ValueError:
        return normalized, None
    return host, port


def _call_with_params(handler, arg: object, params: Mapping[str, object]) -> object:
    if params:
        try:
            return handler(arg, params)
        except TypeError:
            try:
                return handler(arg, **params)
            except TypeError:
                return handler(arg)
    return handler(arg)


def _resolve_run_file(session: Any):
    for name in ('runFile',):
        handler = getattr(session, name, None)
        if callable(handler):
            return handler
    raise AttributeError('dolphindb run file method not found')


def _resolve_run_inline(session: Any):
    for name in ('run', 'runScript', 'runStream'):
        handler = getattr(session, name, None)
        if callable(handler):
            return handler
    raise AttributeError('dolphindb inline run method not found')
