"""DolphinDB client helpers for di-effect.

Responsibility: Create DolphinDB sessions and execute scripts.
Usage: Use to create sessions or run scripts on existing sessions.
Boundary: No pooling or DI provider wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union

from typing_extensions import Protocol

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_core.optional import optional
from di_effect_adapters.db.dolphindb.config import DdbConfig
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.resources.resolver import resolve_resource_path

# ============================================================================
# Dependency Guard
# ============================================================================

_DOLPHINDB = optional('dolphindb')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DolphinDbClient',
    'DolphinDbSession',
    'create_dolphindb_session',
    'run_dolphindb_script',
]

# ============================================================================
# Protocols
# ============================================================================


class DolphinDbClient(Protocol):
    """Minimal DolphinDB client protocol."""

    def run_script(self, script_path: str, params: Mapping[str, object]) -> object:
        """Run a DolphinDB script.

        Args:
            script_path (str): Input script path.
            params (Mapping[str, object]): Input params.

        Returns:
            object: Computed result.
        """


# ============================================================================
# Public API
# ============================================================================


def create_dolphindb_session(
    config: Union[DdbConfig, str],
    *,
    module: Optional[object] = None,
    session_factory: Optional[Callable[[object], object]] = None,
    connect: Optional[Callable[..., Any]] = None,
    user: Optional[str] = None,
    password: Optional[str] = None,
) -> Any:
    """Create and connect a DolphinDB session.

    Args:
        config (Union[DdbConfig, str]): DolphinDB config or URL string.
        module (Optional[object]): Optional DolphinDB module override.
        session_factory (Optional[Callable[[object], object]]): Optional session factory override.
        connect (Optional[Callable[..., Any]]): Optional connect callable override.
        user (Optional[str]): Optional username override.
        password (Optional[str]): Optional password override.

    Returns:
        Any: Connected DolphinDB session.
    """
    resolved_module = module or _DOLPHINDB.require('create_dolphindb_session')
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
    """Execute a DolphinDB script on an existing session.

    Args:
        session (Any): Input session.
        script_path (str): Input script path.
        params (Optional[Mapping[str, object]]): Input params.

    Returns:
        object: Computed result.

    Raises:
        RuntimeError: Raised when the operation fails.
    """
    params = params or {}
    resolved_path = resolve_resource_path(script_path, resource_type='ddb')
    script_path = str(resolved_path)
    try:
        run_file = _resolve_run_file(session)
    except AttributeError as exc:
        run_inline = _resolve_run_inline(session)
        script = read_text(resolved_path, encoding='utf-8')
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
        module: Optional[object] = None,
    ) -> None:
        """Initialize a DolphinDB session wrapper.

        Args:
            url (str): DolphinDB URL.
            user (Optional[str]): Optional username.
            password (Optional[str]): Optional password.
            session (Optional[Any]): Optional pre-created session.
            module (Optional[object]): Optional DolphinDB module override.
        """
        self._url = normalize_non_empty_str(url, field='url')
        self._user = normalize_optional_str(user, field='user')
        self._password = normalize_optional_str(password, field='password')
        if session is None:
            session = create_dolphindb_session(
                self._url,
                user=self._user,
                password=self._password,
                module=module,
            )
        self.session = session

    def run_script(
        self,
        script_path: str,
        params: Optional[Mapping[str, object]] = None,
    ) -> object:
        """Run a script file on the session.

        Args:
            script_path (str): Path to DolphinDB script.
            params (Optional[Mapping[str, object]]): Optional script parameters.

        Returns:
            object: Script execution result.
        """
        return run_dolphindb_script(self.session, script_path, params=params)

    def run_inline(
        self,
        script: str,
        params: Optional[Mapping[str, object]] = None,
    ) -> object:
        """Run inline DolphinDB script text.

        Args:
            script (str): Script text to execute.
            params (Optional[Mapping[str, object]]): Optional script parameters.

        Returns:
            object: Script execution result.

        Raises:
            RuntimeError: If the script does not return a result.
        """
        run_inline = _resolve_run_inline(self.session)
        payload = _call_with_params(run_inline, script, params or {})
        if payload is not None:
            return payload
        raise RuntimeError('DolphinDB did not return a result')


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_session_factory(module: object) -> Any:
    """Resolve session factory.

    Args:
        module (object): Input module.

    Returns:
        Any: Computed result.

    Raises:
        AttributeError: Raised when the operation fails.
    """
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
    """Connect session.

    Args:
        session (Any): Input session.
        url (str): Input url.
        user (Optional[str]): Input user.
        password (Optional[str]): Input password.
        connect (Optional[Callable[..., Any]]): Input connect.
    """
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
    """Return split host port.

    Args:
        url (str): Input url.

    Returns:
        Tuple[str, Optional[int]]: Computed result.
    """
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


def _call_with_params(handler: Any, arg: object, params: Mapping[str, object]) -> object:
    """Return call with params.

    Args:
        handler (Any): Input handler.
        arg (object): Input arg.
        params (Mapping[str, object]): Input params.

    Returns:
        object: Computed result.
    """
    if params:
        try:
            return handler(arg, params)
        except TypeError:
            try:
                return handler(arg, **params)
            except TypeError:
                return handler(arg)
    return handler(arg)


def _resolve_run_file(session: Any) -> Any:
    """Resolve run file.

    Args:
        session (Any): Input session.

    Returns:
        Any: Computed result.

    Raises:
        AttributeError: Raised when the operation fails.
    """
    for name in ('runFile',):
        handler = getattr(session, name, None)
        if callable(handler):
            return handler
    raise AttributeError('dolphindb run file method not found')


def _resolve_run_inline(session: Any) -> Any:
    """Resolve run inline.

    Args:
        session (Any): Input session.

    Returns:
        Any: Computed result.

    Raises:
        AttributeError: Raised when the operation fails.
    """
    for name in ('run', 'runScript', 'runStream'):
        handler = getattr(session, name, None)
        if callable(handler):
            return handler
    raise AttributeError('dolphindb inline run method not found')
