"""Scope manager and lifecycle helpers.

Responsibility: Manage scope lifetimes and instance caches so reuse stays efficient.
Usage: Use ScopeManager to enter/exit scopes and fetch instances.
Boundary: No injector resolution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Any
from typing import Iterator
from typing import Optional

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import MapBackendFactory
from di_effect_compat.map_backend import map_backend
from di_effect_core.constants import MAX_SINGLETON_CACHE_SIZE
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.exceptions.scope import InvalidScopeError
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.scope.async_ops import (
    _get_or_create_scoped_async as _get_or_create_scoped_async_impl,
)
from di_effect_core.scope.async_ops import (
    _get_or_create_singleton_async as _get_or_create_singleton_async_impl,
)
from di_effect_core.scope.context import SCOPE_MISSING
from di_effect_core.scope.context import ScopeContext
from di_effect_core.scope.state import _build_session_state
from di_effect_core.scope.state import _current_request_scope
from di_effect_core.scope.state import _current_request_scope_id
from di_effect_core.scope.state import _current_session_scope
from di_effect_core.scope.state import _current_session_scope_id
from di_effect_core.scope.state import _dispose_instances
from di_effect_core.scope.state import _enter_scope_context
from di_effect_core.scope.state import _get_scoped_instance
from di_effect_core.scope.state import _raw_request_getter
from di_effect_core.scope.state import _raw_session_getter
from di_effect_core.scope.state import _SessionState
from di_effect_core.scope.state import _set_scoped_instance
from di_effect_core.scope.sync_ops import _get_or_create_scoped as _get_or_create_scoped_impl
from di_effect_core.scope.sync_ops import _get_or_create_singleton as _get_or_create_singleton_impl

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SessionToken',
    'ScopeManager',
    'current_scope_name',
]

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class SessionToken:
    """Session token for explicit session propagation across threads."""

    _state: '_SessionState' = attrs.field(alias='_state')

    @property
    def scope(self) -> ScopeContext:
        """Return the current scope context for this session."""
        return self._state.scope


class ScopeManager:
    """Scope manager with version tracking and caches.

    API design: static methods manage global/context-local scope state
    (enter/exit scopes, get/set instances) that is inherently process-wide
    via ``contextvars``. Instance methods manage per-injector caches
    (singletons, version tracking, locking) that are bound to a specific
    ``Injector`` lifetime.
    """

    # Lifecycle
    def __init__(
        self,
        version_id: int,
        lock: Optional[Any] = None,
        *,
        max_singletons: Optional[int] = MAX_SINGLETON_CACHE_SIZE,
        map_backend_factory: Optional[MapBackendFactory] = None,
    ) -> None:
        """Initialize the scope manager.

        Args:
            version_id (int): Version identifier for scope cache validity.
            lock (Optional[Any]): Optional lock for thread-safe operations.
            max_singletons (Optional[int]): Maximum cached singleton instances.
            map_backend_factory (Optional[MapBackendFactory]): Factory for map backend storage.
        """
        self._version_id = version_id
        self._map_backend_factory = map_backend_factory or map_backend
        self._singletons: MapBackend = self._map_backend_factory()
        self._singleton_waiters = {}
        self._scoped_waiters = {}
        self._lock = lock
        self._max_singletons = max_singletons

    def assert_version(self, version_id: int) -> None:
        """Assert that the scope version matches.

        Args:
            version_id (int): Expected version identifier.

        Raises:
            ContractError: If the version does not match.
        """
        if version_id != self._version_id:
            raise ContractError('Scope version mismatch')

    def update_version(self, version_id: int) -> None:
        """Update the scope version and reset singletons.

        Args:
            version_id (int): New version identifier.

        Raises:
            ContractError: If a scope is currently active.
        """
        if version_id == self._version_id:
            return
        if self.current() is not None or self.current_session() is not None:
            raise ContractError('Cannot update scope version with active scope')
        self._version_id = version_id
        self._singletons = self._map_backend_factory()
        self._singleton_waiters = {}
        self._scoped_waiters = {}

    # Scope Context
    @staticmethod
    def current() -> Optional[ScopeContext]:
        """Return the current request scope context, if any.

        Returns:
            Optional[ScopeContext]: Current request scope context or ``None``.
        """
        return _current_request_scope.get()

    @staticmethod
    def current_session() -> Optional[ScopeContext]:
        """Return the current session scope context, if any.

        Returns:
            Optional[ScopeContext]: Current session scope context or ``None``.
        """
        state = _current_session_scope.get()
        if state is None:
            return None
        return state.scope

    @staticmethod
    @contextmanager
    def enter_scope(**bindings: Any) -> Iterator[ScopeContext]:
        """Enter a request scope context.

        Args:
            **bindings (Any): Dependency bindings to seed the scope.

        Yields:
            ScopeContext: Scope context for the active request scope.
        """
        with _enter_scope_context(_current_request_scope, **bindings) as scope_context:
            yield scope_context

    @staticmethod
    def new_session(**bindings: Any) -> SessionToken:
        """Create a new session token.

        Args:
            **bindings (Any): Dependency bindings to seed the session.

        Returns:
            SessionToken: Session token for explicit propagation.
        """
        parent_state = _current_session_scope.get()
        return SessionToken(_build_session_state(parent_state, bindings))

    @staticmethod
    @contextmanager
    def bind_session(token: SessionToken) -> Iterator[ScopeContext]:
        """Bind a session token to the current context.

        Args:
            token (SessionToken): SessionToken to bind.

        Yields:
            ScopeContext: Scope context for the active session.
        """
        token_state = token._state
        token_var = _current_session_scope.set(token_state)
        try:
            yield token_state.scope
        finally:
            _current_session_scope.reset(token_var)

    @staticmethod
    def close_session(token: SessionToken) -> None:
        """Dispose a session token and its instances.

        Args:
            token (SessionToken): Session token to dispose.
        """
        ScopeManager.clear_session(token)

    @staticmethod
    @contextmanager
    def enter_session(**bindings: Any) -> Iterator[ScopeContext]:
        """Enter a session scope context.

        Args:
            **bindings (Any): Dependency bindings to seed the scope.

        Yields:
            ScopeContext: Scope context for the active session.
        """
        token = ScopeManager.new_session(**bindings)
        with ScopeManager.bind_session(token) as scope_context:
            try:
                yield scope_context
            finally:
                ScopeManager.close_session(token)

    @staticmethod
    def clear_session(token: Optional[SessionToken] = None) -> None:
        """Clear the session scope and dispose instances.

        Args:
            token (Optional[SessionToken]): Optional SessionToken to clear. Defaults to the
                current session.

        Notes:
            Resets the session scope to an empty context.
        """
        state = token._state if token is not None else _current_session_scope.get()
        if state is None:
            return
        _dispose_instances(state.scope)
        state.scope = ScopeContext()
        state.scope_id = object()

    # Instance Access
    @staticmethod
    def get_request_instance(dep_key: DepKey) -> Optional[Any]:
        """Return a request-scoped instance if present.

        Args:
            dep_key (DepKey): Dependency key to look up.

        Returns:
            Optional[Any]: Instance or ``None`` when missing.
        """
        result = _get_scoped_instance(_current_request_scope, dep_key)
        return None if result is SCOPE_MISSING else result

    @staticmethod
    def set_request_instance(dep_key: DepKey, instance: Any) -> None:
        """Set a request-scoped instance.

        Args:
            dep_key (DepKey): Dependency key to bind.
            instance (Any): Instance to store.
        """
        _set_scoped_instance(
            _current_request_scope,
            dep_key,
            instance,
            'No active request scope. Use ScopeManager.enter_scope().',
        )

    @staticmethod
    def get_session_instance(dep_key: DepKey) -> Optional[Any]:
        """Return a session-scoped instance if present.

        Args:
            dep_key (DepKey): Dependency key to look up.

        Returns:
            Optional[Any]: Instance or ``None`` when missing.
        """
        result = _get_scoped_instance(_current_session_scope, dep_key)
        return None if result is SCOPE_MISSING else result

    @staticmethod
    def set_session_instance(dep_key: DepKey, instance: Any) -> None:
        """Set a session-scoped instance.

        Args:
            dep_key (DepKey): Dependency key to bind.
            instance (Any): Instance to store.
        """
        _set_scoped_instance(
            _current_session_scope,
            dep_key,
            instance,
            'No active session scope. Use ScopeManager.enter_session().',
        )

    def get_instance(
        self,
        dep_key: DepKey,
        reg: Registration,
        create_instance: Any,
    ) -> Any:
        """Resolve an instance based on the registration scope.

        Args:
            dep_key (DepKey): Dependency key to resolve.
            reg (Registration): Registration describing the scope.
            create_instance (Any): Callable to create a new instance.

        Returns:
            Any: Resolved instance.

        Raises:
            InvalidScopeError: If the scope is unknown.
        """
        key = ensure_dep_key(dep_key)

        if reg.scope == Scope.TRANSIENT:
            return create_instance()

        if reg.scope == Scope.SINGLETON:
            return self._get_or_create_singleton(key, create_instance)

        if reg.scope == Scope.REQUEST:
            return self._get_or_create_scoped(
                key,
                create_instance,
                _raw_request_getter,
                self.set_request_instance,
                _current_request_scope,
                'No active request scope. Use ScopeManager.enter_scope().',
            )

        if reg.scope == Scope.SESSION:
            return self._get_or_create_scoped(
                key,
                create_instance,
                _raw_session_getter,
                self.set_session_instance,
                _current_session_scope,
                'No active session scope. Use ScopeManager.enter_session().',
            )

        raise InvalidScopeError(f'Unknown scope: {reg.scope}')

    async def get_instance_async(
        self,
        dep_key: DepKey,
        reg: Registration,
        create_instance: Any,
    ) -> Any:
        """Resolve an instance asynchronously based on scope.

        Args:
            dep_key (DepKey): Dependency key to resolve.
            reg (Registration): Registration describing the scope.
            create_instance (Any): Awaitable factory for a new instance.

        Returns:
            Any: Resolved instance.

        Raises:
            InvalidScopeError: If the scope is unknown.
        """
        key = ensure_dep_key(dep_key)

        if reg.scope == Scope.TRANSIENT:
            return await create_instance()

        if reg.scope == Scope.SINGLETON:
            return await self._get_or_create_singleton_async(key, create_instance)

        if reg.scope == Scope.REQUEST:
            return await self._get_or_create_scoped_async(
                key,
                create_instance,
                _raw_request_getter,
                self.set_request_instance,
                _current_request_scope,
                'No active request scope. Use ScopeManager.enter_scope().',
                _current_request_scope_id,
            )

        if reg.scope == Scope.SESSION:
            return await self._get_or_create_scoped_async(
                key,
                create_instance,
                _raw_session_getter,
                self.set_session_instance,
                _current_session_scope,
                'No active session scope. Use ScopeManager.enter_session().',
                _current_session_scope_id,
            )

        raise InvalidScopeError(f'Unknown scope: {reg.scope}')

    def iter_singletons(self) -> Any:
        """Return an iterator over singleton instances.

        Returns:
            Any: Iterator over cached singleton entries.
        """
        return self._singletons.items()

    # Internal Helpers
    def _get_singletons(self) -> MapBackend:
        return self._singletons

    def _set_singletons(self, singletons: MapBackend) -> None:
        self._singletons = singletons

    def _get_or_create_singleton(self, key: DepKey, create_instance) -> Any:
        return _get_or_create_singleton_impl(
            key=key,
            create_instance=create_instance,
            get_singletons=self._get_singletons,
            set_singletons=self._set_singletons,
            max_singletons=self._max_singletons,
            lock=self._lock,
        )

    def _get_or_create_scoped(
        self,
        key: DepKey,
        create_instance,
        getter,
        setter,
        current_var,
        error_message: str,
    ) -> Any:
        return _get_or_create_scoped_impl(
            key=key,
            create_instance=create_instance,
            getter=getter,
            setter=setter,
            current_var=current_var,
            error_message=error_message,
            lock=self._lock,
        )

    async def _get_or_create_singleton_async(self, key: DepKey, create_instance) -> Any:
        return await _get_or_create_singleton_async_impl(
            key=key,
            create_instance=create_instance,
            get_singletons=self._get_singletons,
            set_singletons=self._set_singletons,
            max_singletons=self._max_singletons,
            lock=self._lock,
            waiters=self._singleton_waiters,
        )

    async def _get_or_create_scoped_async(
        self,
        key: DepKey,
        create_instance,
        getter,
        setter,
        current_var,
        error_message: str,
        scope_id_getter,
    ) -> Any:
        return await _get_or_create_scoped_async_impl(
            key=key,
            create_instance=create_instance,
            getter=getter,
            setter=setter,
            current_var=current_var,
            error_message=error_message,
            waiters=self._scoped_waiters,
            scope_id_getter=scope_id_getter,
            lock=self._lock,
        )


def current_scope_name() -> str:
    """Return the current active scope name.

    Returns:
        str: Scope name string ("request", "session", or "global").

    Notes:
        Uses thread/context-local state to detect active scopes.
    """
    if ScopeManager.current() is not None:
        return 'request'
    if ScopeManager.current_session() is not None:
        return 'session'
    return 'global'
