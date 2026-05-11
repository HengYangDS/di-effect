"""Scope manager and lifecycle helpers.

Responsibility: Manage scope lifetimes and instance caches so reuse stays efficient.
Usage: Use ScopeManager to enter/exit scopes and fetch instances.
Boundary: No injector resolution logic.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import contextvars
from contextlib import contextmanager
from typing import AsyncContextManager
from typing import Awaitable
from typing import Callable
from typing import ContextManager
from typing import Dict
from typing import Iterable
from typing import Iterator
from typing import Optional
from typing import Tuple
from typing import cast

import di_effect_compat.runtime.attrs as attrs
import di_effect_core.scope.async_ops as scope_async_ops
import di_effect_core.scope.runtime.active as scope_active
import di_effect_core.scope.runtime.cleanup as scope_cleanup
import di_effect_core.scope.runtime.instances as scope_instances
import di_effect_core.scope.runtime.session as scope_session
import di_effect_core.scope.sync_ops as scope_sync_ops
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import MapBackendFactory
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_core.constants import MAX_SINGLETON_CACHE_SIZE
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.scope import InvalidScopeError
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.scope.context import _SCOPE_MISSING
from di_effect_core.scope.context import ScopeContext

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class SessionToken:
    """Session token for explicit session propagation across threads."""

    _binding: 'scope_session.SessionScopeBinding' = attrs.field(alias='_binding')

    @property
    def scope(self) -> ScopeContext:
        """Return the current scope context for this session."""
        return self._binding.scope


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
        lock: Optional[object] = None,
        *,
        max_singletons: Optional[int] = MAX_SINGLETON_CACHE_SIZE,
        map_backend_factory: Optional[MapBackendFactory] = None,
    ) -> None:
        """Initialize the scope manager."""
        self._version_id = version_id
        self._map_backend_factory = map_backend_factory or map_backend
        self._singletons: MapBackend[DepKey, object] = self._map_backend_factory(None)
        self._singleton_waiters: Dict[object, asyncio.Future] = {}
        self._scoped_waiters: Dict[object, asyncio.Future] = {}
        self._lock = lock
        self._max_singletons = max_singletons

    def assert_version(self, version_id: int) -> None:
        """Assert that the scope version matches."""
        if version_id != self._version_id:
            raise ContractError('Scope version mismatch')

    def update_version(self, version_id: int) -> None:
        """Update the scope version and reset singletons."""
        if version_id == self._version_id:
            return
        if self.current() is not None or self.current_session() is not None:
            raise ContractError('Cannot update scope version with active scope')
        self._version_id = version_id
        self._singletons = self._map_backend_factory(None)
        self._singleton_waiters = {}
        self._scoped_waiters = {}

    # Scope Context
    @staticmethod
    def current() -> Optional[ScopeContext]:
        """Return the current request scope context, if any."""
        return scope_active.REQUEST_SCOPE_CONTEXT_VAR.get()

    @staticmethod
    def current_session() -> Optional[ScopeContext]:
        """Return the current session scope context, if any."""
        binding = scope_active.SESSION_SCOPE_BINDING_VAR.get()
        if binding is None:
            return None
        return binding.scope

    @staticmethod
    @contextmanager
    def enter_scope(**bindings: object) -> Iterator[ScopeContext]:
        """Enter a request scope context."""
        with scope_active.enter_request_scope_context(**bindings) as scope_context:
            yield scope_context

    @staticmethod
    def new_session(**bindings: object) -> SessionToken:
        """Create a new session token."""
        parent_binding = scope_active.SESSION_SCOPE_BINDING_VAR.get()
        return SessionToken(
            scope_session.build_session_scope_binding(parent_binding, bindings),
        )

    @staticmethod
    @contextmanager
    def bind_session(token: SessionToken) -> Iterator[ScopeContext]:
        """Bind a session token to the current context."""
        with scope_active.bind_session_scope_binding(token._binding) as scope_context:
            yield scope_context

    @staticmethod
    def close_session(token: SessionToken) -> None:
        """Dispose a session token and its instances."""
        ScopeManager.clear_session(token)

    @staticmethod
    @contextmanager
    def enter_session(**bindings: object) -> Iterator[ScopeContext]:
        """Enter a session scope context."""
        token = ScopeManager.new_session(**bindings)
        with ScopeManager.bind_session(token) as scope_context:
            try:
                yield scope_context
            finally:
                ScopeManager.close_session(token)

    @staticmethod
    def clear_session(token: Optional[SessionToken] = None) -> None:
        """Clear the session scope and dispose instances.

        Notes:
            Resets the session scope to an empty context.
        """
        binding = (
            token._binding if token is not None else scope_active.SESSION_SCOPE_BINDING_VAR.get()
        )
        if binding is None:
            return
        scope_cleanup.dispose_scope_instances(binding.scope)
        binding.scope = ScopeContext()
        binding.scope_id = object()

    # Instance Access
    @staticmethod
    def get_request_instance(dep_key: DepKey) -> Optional[object]:
        """Return a request-scoped instance if present."""
        result = scope_instances.get_scoped_instance(
            scope_active.REQUEST_SCOPE_CONTEXT_VAR,
            dep_key,
        )
        return None if result is _SCOPE_MISSING else result

    @staticmethod
    def set_request_instance(dep_key: DepKey, instance: object) -> None:
        """Set a request-scoped instance."""
        scope_instances.set_scoped_instance(
            scope_active.REQUEST_SCOPE_CONTEXT_VAR,
            dep_key,
            instance,
            'No active request scope. Use ScopeManager.enter_scope().',
        )

    @staticmethod
    def get_session_instance(dep_key: DepKey) -> Optional[object]:
        """Return a session-scoped instance if present."""
        result = scope_instances.get_scoped_instance(
            scope_active.SESSION_SCOPE_BINDING_VAR,
            dep_key,
        )
        return None if result is _SCOPE_MISSING else result

    @staticmethod
    def set_session_instance(dep_key: DepKey, instance: object) -> None:
        """Set a session-scoped instance."""
        scope_instances.set_scoped_instance(
            scope_active.SESSION_SCOPE_BINDING_VAR,
            dep_key,
            instance,
            'No active session scope. Use ScopeManager.enter_session().',
        )

    def get_instance(
        self,
        dep_key: DepKey,
        reg: Registration,
        create_instance: Callable[[], object],
    ) -> object:
        """Resolve an instance based on the registration scope."""
        key = ensure_dep_key(dep_key)

        if reg.scope == Scope.TRANSIENT:
            return create_instance()

        if reg.scope == Scope.SINGLETON:
            return self._get_or_create_singleton(key, create_instance)

        if reg.scope == Scope.REQUEST:
            return self._get_or_create_scoped(
                key,
                create_instance,
                scope_instances.get_raw_request_instance,
                self.set_request_instance,
                scope_active.REQUEST_SCOPE_CONTEXT_VAR,
                'No active request scope. Use ScopeManager.enter_scope().',
            )

        if reg.scope == Scope.SESSION:
            return self._get_or_create_scoped(
                key,
                create_instance,
                scope_instances.get_raw_session_instance,
                self.set_session_instance,
                scope_active.SESSION_SCOPE_BINDING_VAR,
                'No active session scope. Use ScopeManager.enter_session().',
            )

        raise InvalidScopeError(f'Unknown scope: {reg.scope}')

    async def get_instance_async(
        self,
        dep_key: DepKey,
        reg: Registration,
        create_instance: Callable[[], Awaitable[object]],
    ) -> object:
        """Resolve an instance asynchronously based on scope."""
        key = ensure_dep_key(dep_key)

        if reg.scope == Scope.TRANSIENT:
            return await create_instance()

        if reg.scope == Scope.SINGLETON:
            return await self._get_or_create_singleton_async(key, create_instance)

        if reg.scope == Scope.REQUEST:
            return await self._get_or_create_scoped_async(
                key,
                create_instance,
                scope_instances.get_raw_request_instance,
                self.set_request_instance,
                scope_active.REQUEST_SCOPE_CONTEXT_VAR,
                'No active request scope. Use ScopeManager.enter_scope().',
                scope_active.current_request_scope_id,
            )

        if reg.scope == Scope.SESSION:
            return await self._get_or_create_scoped_async(
                key,
                create_instance,
                scope_instances.get_raw_session_instance,
                self.set_session_instance,
                scope_active.SESSION_SCOPE_BINDING_VAR,
                'No active session scope. Use ScopeManager.enter_session().',
                scope_active.current_session_scope_id,
            )

        raise InvalidScopeError(f'Unknown scope: {reg.scope}')

    def iter_singletons(self) -> Iterable[Tuple[DepKey, object]]:
        """Return an iterator over singleton instances."""
        return self._singletons.items()

    # Internal Helpers
    def _get_singletons(self) -> MapBackend[DepKey, object]:
        return self._singletons

    def _set_singletons(self, singletons: MapBackend[DepKey, object]) -> None:
        self._singletons = singletons

    def _get_or_create_singleton(
        self, key: DepKey, create_instance: Callable[[], object]
    ) -> object:
        return scope_sync_ops.get_or_create_singleton(
            key=key,
            create_instance=create_instance,
            get_singletons=self._get_singletons,
            set_singletons=self._set_singletons,
            max_singletons=self._max_singletons,
            lock=cast(Optional[ContextManager[object]], self._lock),
        )

    def _get_or_create_scoped(
        self,
        key: DepKey,
        create_instance: Callable[[], object],
        getter: Callable[[DepKey], object],
        setter: Callable[[DepKey, object], None],
        current_var: contextvars.ContextVar,
        error_message: str,
    ) -> object:
        return scope_sync_ops.get_or_create_scoped(
            key=key,
            create_instance=create_instance,
            getter=getter,
            setter=setter,
            current_var=current_var,
            error_message=error_message,
            lock=cast(Optional[ContextManager[object]], self._lock),
        )

    async def _get_or_create_singleton_async(
        self, key: DepKey, create_instance: Callable[[], Awaitable[object]]
    ) -> object:
        return await scope_async_ops.get_or_create_singleton_async(
            key=key,
            create_instance=create_instance,
            get_singletons=self._get_singletons,
            set_singletons=self._set_singletons,
            max_singletons=self._max_singletons,
            lock=cast(Optional[AsyncContextManager[object]], self._lock),
            waiters=self._singleton_waiters,
        )

    async def _get_or_create_scoped_async(
        self,
        key: DepKey,
        create_instance: Callable[[], Awaitable[object]],
        getter: Callable[[DepKey], object],
        setter: Callable[[DepKey, object], None],
        current_var: contextvars.ContextVar,
        error_message: str,
        scope_id_getter: Callable[[], object],
    ) -> object:
        return await scope_async_ops.get_or_create_scoped_async(
            key=key,
            create_instance=create_instance,
            getter=getter,
            setter=setter,
            current_var=current_var,
            error_message=error_message,
            waiters=self._scoped_waiters,
            scope_id_getter=scope_id_getter,
            lock=cast(Optional[AsyncContextManager[object]], self._lock),
        )


def current_scope_name() -> str:
    """Return the current active scope name.

    Notes:
        Uses thread/context-local state to detect active scopes.
    """
    if ScopeManager.current() is not None:
        return 'request'
    if ScopeManager.current_session() is not None:
        return 'session'
    return 'global'
