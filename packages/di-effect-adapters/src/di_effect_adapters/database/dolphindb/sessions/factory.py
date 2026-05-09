"""DolphinDB session factory surface.

Responsibility: Resolve session factories, instantiate sessions, and connect them with DolphinDB-specific options.
Usage: Use when a caller needs a connected raw DolphinDB session.
Boundary: Session wrapping, pooling, and script execution live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_adapters.database.dolphindb.config.connection.connect import connect_argument_items
from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.config.connection.profile import DdbConnectionConfig
from di_effect_adapters.database.dolphindb.config.connection.session import session_argument_items
from di_effect_adapters.database.dolphindb.config.resolution import resolve_ddb_connection_config
from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_DOLPHINDB

# ============================================================================
# Types and Constants
# ============================================================================

_DOLPHINDB = adapter_optional_dependency(DEPENDENCY_DOLPHINDB)
_SESSION_KEYWORD_ALIASES: Dict[str, Tuple[str, ...]] = {
    'enableASYNC': ('enableASYN',),
}

# ============================================================================
# Public API
# ============================================================================


def create_dolphindb_session(
    config: Union[DdbConnectionConfig, DdbEndpoint, str],
    *,
    module: Optional[object] = None,
    session_factory: Optional[Callable[..., object]] = None,
    connect: Optional[Callable[..., object]] = None,
    user: Optional[str] = None,
    password: Optional[str] = None,
) -> object:
    """Create and connect a DolphinDB session."""
    resolved_module = module or _DOLPHINDB.require('create_dolphindb_session')
    resolved_config = resolve_ddb_connection_config(config, user=user, password=password)
    return _create_connected_session(
        resolved_config,
        module=resolved_module,
        session_factory=session_factory,
        connect=connect,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _create_connected_session(
    config: DdbConnectionConfig,
    *,
    module: object,
    session_factory: Optional[Callable[..., object]] = None,
    connect: Optional[Callable[..., object]] = None,
) -> object:
    """Create and connect a DolphinDB session using the resolved config."""
    factory = session_factory or _resolve_session_factory(module)
    session = _instantiate_session(factory, session_argument_items(config))
    _connect_session(session, config, connect=connect)
    return session


def _resolve_session_factory(module: object) -> Callable[..., object]:
    """Resolve the DolphinDB session factory from the vendor module."""
    for name in ('Session', 'session'):
        factory = getattr(module, name, None)
        if callable(factory):
            return factory
    raise AttributeError('dolphindb session factory not found')


def _instantiate_session(
    factory: Callable[..., object],
    keyword_arguments: Iterable[Tuple[str, object]],
) -> object:
    """Instantiate a session with DolphinDB `Session(...)` options when supported."""
    arguments = _prepare_keyword_arguments(
        factory,
        dict(keyword_arguments),
        label='DolphinDB Session(...)',
        aliases=_SESSION_KEYWORD_ALIASES,
        strict=False,
    )
    if not arguments:
        return factory()
    return factory(**arguments)


def _connect_session(
    session: object,
    config: DdbConnectionConfig,
    *,
    connect: Optional[Callable[..., object]] = None,
) -> None:
    """Connect a session using DolphinDB connect semantics when possible."""
    connector = connect or getattr(session, 'connect', None)
    if not callable(connector):
        return
    endpoint = config.endpoint
    host = endpoint.host
    port = endpoint.port
    option_arguments = dict(connect_argument_items(config))
    base_arguments = _connect_base_arguments(config, host, port)
    if option_arguments and port is None:
        raise ValueError('DolphinDB connect options require address with explicit host:port')
    if port is not None:
        if option_arguments:
            arguments = _prepare_keyword_arguments(
                connector,
                {**base_arguments, **option_arguments},
                label='DolphinDB Session.connect',
                strict=True,
            )
            _normalize_collection_arguments(arguments)
            connector(**arguments)
            return
        arguments = _prepare_keyword_arguments(
            connector,
            base_arguments,
            label='DolphinDB Session.connect',
            strict=False,
        )
        if arguments:
            connector(**arguments)
            return
    _connect_session_positionally(
        connector,
        address=endpoint.address,
        host=host,
        port=port,
        user=endpoint.user,
        password=endpoint.password,
    )


def _connect_base_arguments(
    config: DdbConnectionConfig,
    host: str,
    port: Optional[int],
) -> Dict[str, object]:
    """Build identity arguments shared by connect keyword and positional calls."""
    if port is None:
        return {}
    arguments: Dict[str, object] = {
        'host': host,
        'port': port,
    }
    if config.endpoint.user is not None:
        arguments['userid'] = config.endpoint.user
    if config.endpoint.password is not None:
        arguments['password'] = config.endpoint.password
    return arguments


def _normalize_collection_arguments(arguments: Dict[str, object]) -> None:
    """Coerce collection-valued arguments to the shapes DolphinDB connect expects."""
    high_availability_sites = arguments.get('highAvailabilitySites')
    if isinstance(high_availability_sites, tuple):
        arguments['highAvailabilitySites'] = list(high_availability_sites)


def _connect_session_positionally(
    connector: Callable[..., object],
    *,
    address: str,
    host: str,
    port: Optional[int],
    user: Optional[str],
    password: Optional[str],
) -> None:
    """Connect using compatibility positional fallbacks for stubs and alternate wrappers."""
    attempts: List[Tuple[object, ...]] = []
    if port is not None and user is not None and password is not None:
        attempts.append((host, port, user, password))
    if port is not None:
        attempts.append((host, port))
    if user is not None and password is not None:
        attempts.append((address, user, password))
    attempts.append((address,))
    last_error = None
    for args in attempts:
        try:
            connector(*args)
            return
        except TypeError as exc:
            last_error = exc
            continue
    if last_error is not None:
        raise last_error


def _prepare_keyword_arguments(
    handler: Callable[..., object],
    kwargs: Dict[str, object],
    *,
    label: str,
    aliases: Optional[Dict[str, Tuple[str, ...]]] = None,
    strict: bool,
) -> Dict[str, object]:
    """Prepare keyword arguments against one callable signature."""
    if not kwargs:
        return {}
    accepted = _accepted_keyword_names(handler)
    if accepted is None:
        return dict(kwargs)
    resolved = _resolve_keyword_aliases(kwargs, accepted, aliases or {})
    unsupported = sorted(name for name in resolved if name not in accepted)
    if unsupported:
        if strict:
            joined = ', '.join(unsupported)
            message = f'{label} does not support keyword arguments: {joined}'
            raise TypeError(message)
        return {}
    return resolved


def _accepted_keyword_names(handler: Callable[..., object]) -> Optional[Tuple[str, ...]]:
    """Return accepted keyword names when a callable exposes a stable signature."""
    try:
        signature = inspect.signature(handler)
    except (TypeError, ValueError):
        return None
    accepted = []
    for parameter in signature.parameters.values():
        if parameter.kind == inspect.Parameter.VAR_KEYWORD:
            return None
        if parameter.kind in (
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        ):
            accepted.append(parameter.name)
    return tuple(accepted)


def _resolve_keyword_aliases(
    kwargs: Dict[str, object],
    accepted: Tuple[str, ...],
    aliases: Dict[str, Tuple[str, ...]],
) -> Dict[str, object]:
    """Rename keyword arguments onto accepted aliases when the runtime exposes them."""
    accepted_names = set(accepted)
    resolved: Dict[str, object] = {}
    for name, value in kwargs.items():
        if name in accepted_names:
            resolved[name] = value
            continue
        candidate_names = aliases.get(name, ())
        alias_name = next(
            (candidate for candidate in candidate_names if candidate in accepted_names), None
        )
        if alias_name is None:
            resolved[name] = value
            continue
        resolved[alias_name] = value
    return resolved
