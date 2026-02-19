"""Scope manager and lifecycle helpers.

Responsibility: Manage scope lifetimes and instance caches so reuse stays efficient.
Usage: Use ScopeManager to enter/exit scopes and fetch instances.
Boundary: No injector resolution logic.
"""

# ============================================================================
# Imports
# ============================================================================

import contextvars
from contextlib import contextmanager
from typing import Any
from typing import Optional

from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import map_backend
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.exceptions.scope import InvalidScopeError
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.scope.context import ScopeContext

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ScopeManager',
    'current_scope_name',
]

# ============================================================================
# Types and Constants
# ============================================================================

_SCOPE_CLEANUP_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


class ScopeManager:
    """Scope manager with version tracking and caches."""

    def __init__(self, version_id: int, lock: Optional[Any] = None) -> None:
        self._version_id = version_id
        self._singletons: MapBackend = map_backend()
        self._lock = lock

    def assert_version(self, version_id: int) -> None:
        """Assert that the scope version matches.

        Args:
            version_id: Expected version identifier.
        Raises:
            ContractError: If the version does not match.
        """
        if version_id != self._version_id:
            raise ContractError('Scope version mismatch')

    def update_version(self, version_id: int) -> None:
        """Update the scope version and reset singletons.

        Args:
            version_id: New version identifier.
        Raises:
            ContractError: If a scope is currently active.
        """
        if version_id == self._version_id:
            return
        if self.current() is not None or self.current_session() is not None:
            raise ContractError('Cannot update scope version with active scope')
        self._version_id = version_id
        self._singletons = map_backend()

    @staticmethod
    def current() -> Optional[ScopeContext]:
        """Return the current request scope context, if any."""
        return _current_request_scope.get()

    @staticmethod
    def current_session() -> Optional[ScopeContext]:
        """Return the current session scope context, if any."""
        return _current_session_scope.get()

    @staticmethod
    @contextmanager
    def enter_scope(**bindings: Any):
        """Enter a request scope context.

        Args:
            **bindings: Dependency bindings to seed the scope.
        Yields:
            ScopeContext for the active scope.
        """
        with _enter_scope_context(_current_request_scope, **bindings) as scope_context:
            yield scope_context

    @staticmethod
    @contextmanager
    def enter_session(**bindings: Any):
        """Enter a session scope context.

        Args:
            **bindings: Dependency bindings to seed the scope.
        Yields:
            ScopeContext for the active scope.
        """
        with _enter_scope_context(_current_session_scope, **bindings) as scope_context:
            yield scope_context

    @staticmethod
    @contextmanager
    def enter_session_scope(**bindings: Any):
        """Enter a session scope context (alias).

        Args:
            **bindings: Dependency bindings to seed the scope.
        Yields:
            ScopeContext for the active scope.
        """
        with ScopeManager.enter_session(**bindings) as scope_context:
            yield scope_context

    @staticmethod
    @contextmanager
    def enter_tenant_scope(**bindings: Any):
        """Enter a tenant scope context (alias of session scope).

        Args:
            **bindings: Dependency bindings to seed the scope.
        Yields:
            ScopeContext for the active scope.
        """
        with ScopeManager.enter_session(**bindings) as scope_context:
            yield scope_context

    @staticmethod
    def clear_session() -> None:
        """Clear the current session scope and dispose instances.

        Notes:
            Resets the session scope to an empty context.
        """
        current = _current_session_scope.get()
        if current is not None:
            ScopeManager._dispose_instances(current)
            _current_session_scope.set(ScopeContext())

    @staticmethod
    def get_request_instance(dep_key: DepKey) -> Optional[Any]:
        """Return a request-scoped instance if present.

        Args:
            dep_key: Dependency key to look up.
        Returns:
            Instance or None when missing.
        """
        return _get_scoped_instance(_current_request_scope, dep_key)

    @staticmethod
    def set_request_instance(dep_key: DepKey, instance: Any) -> None:
        """Set a request-scoped instance.

        Args:
            dep_key: Dependency key to bind.
            instance: Instance to store.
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
            dep_key: Dependency key to look up.
        Returns:
            Instance or None when missing.
        """
        return _get_scoped_instance(_current_session_scope, dep_key)

    @staticmethod
    def set_session_instance(dep_key: DepKey, instance: Any) -> None:
        """Set a session-scoped instance.

        Args:
            dep_key: Dependency key to bind.
            instance: Instance to store.
        """
        _set_scoped_instance(
            _current_session_scope,
            dep_key,
            instance,
            'No active session scope. Use ScopeManager.enter_session().',
        )

    def _get_or_create_singleton(self, key: DepKey, create_instance) -> Any:
        """Return or create singleton."""
        if key in self._singletons:
            return self._singletons[key]
        if self._lock is not None:
            with self._lock:
                if key in self._singletons:
                    return self._singletons[key]
                instance = create_instance()
                self._singletons = self._singletons.set(key, instance)
                return instance
        instance = create_instance()
        self._singletons = self._singletons.set(key, instance)
        return instance

    def _get_or_create_scoped(self, key: DepKey, create_instance, getter, setter) -> Any:
        """Return or create scoped."""
        instance = getter(key)
        if instance is not None:
            return instance
        if self._lock is not None:
            with self._lock:
                instance = getter(key)
                if instance is not None:
                    return instance
                created = create_instance()
                setter(key, created)
                return created
        created = create_instance()
        setter(key, created)
        return created

    async def _get_or_create_singleton_async(self, key: DepKey, create_instance) -> Any:
        """Return or create singleton async."""
        if key in self._singletons:
            return self._singletons[key]
        if self._lock is not None:
            async with self._lock:
                if key in self._singletons:
                    return self._singletons[key]
                instance = await create_instance()
                self._singletons = self._singletons.set(key, instance)
                return instance
        instance = await create_instance()
        self._singletons = self._singletons.set(key, instance)
        return instance

    async def _get_or_create_scoped_async(
        self,
        key: DepKey,
        create_instance,
        getter,
        setter,
    ) -> Any:
        """Return or create scoped async."""
        instance = getter(key)
        if instance is not None:
            return instance
        if self._lock is not None:
            async with self._lock:
                instance = getter(key)
                if instance is not None:
                    return instance
                created = await create_instance()
                setter(key, created)
                return created
        created = await create_instance()
        setter(key, created)
        return created

    def get_instance(self, dep_key: DepKey, reg: Registration, create_instance) -> Any:
        """Resolve an instance based on the registration scope.

        Args:
            dep_key: Dependency key to resolve.
            reg: Registration describing the scope.
            create_instance: Callable to create a new instance.
        Returns:
            Resolved instance.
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
                self.get_request_instance,
                self.set_request_instance,
            )

        if reg.scope == Scope.SESSION:
            return self._get_or_create_scoped(
                key,
                create_instance,
                self.get_session_instance,
                self.set_session_instance,
            )

        raise InvalidScopeError(f'Unknown scope: {reg.scope}')

    def iter_singletons(self):
        """Return an iterator over singleton instances."""
        return self._singletons.items()

    @staticmethod
    def _dispose_instances(scope_context: ScopeContext) -> None:
        """Internal helper for dispose instances."""
        items = sorted(scope_context._instances.items(), key=lambda item: key_id(item[0]))
        for _, instance in items:
            _dispose_instance(instance)

    async def get_instance_async(self, dep_key: DepKey, reg: Registration, create_instance) -> Any:
        """Resolve an instance asynchronously based on scope.

        Args:
            dep_key: Dependency key to resolve.
            reg: Registration describing the scope.
            create_instance: Awaitable factory for new instance.
        Returns:
            Resolved instance.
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
                self.get_request_instance,
                self.set_request_instance,
            )

        if reg.scope == Scope.SESSION:
            return await self._get_or_create_scoped_async(
                key,
                create_instance,
                self.get_session_instance,
                self.set_session_instance,
            )

        raise InvalidScopeError(f'Unknown scope: {reg.scope}')


def current_scope_name() -> str:
    """Return the current active scope name.

    Returns:
        Scope name string ("request", "session", or "global").
    Notes:
        Uses thread/context-local state to detect active scopes.
    """
    if ScopeManager.current() is not None:
        return 'request'
    if ScopeManager.current_session() is not None:
        return 'session'
    return 'global'


# ============================================================================
# Private Helpers
# ============================================================================


@contextmanager
def _enter_scope_context(current_var: contextvars.ContextVar, **bindings: Any):
    """Internal helper for enter scope context."""
    parent = current_var.get()
    scope_context = ScopeContext(_parent=parent)

    for key, value in bindings.items():
        scope_context = scope_context.set(NameKey(key), value)

    token = current_var.set(scope_context)
    try:
        yield scope_context
    finally:
        current_scope = current_var.get()
        current_var.reset(token)
        if current_scope is not None:
            ScopeManager._dispose_instances(current_scope)


def _get_scoped_instance(current_var: contextvars.ContextVar, dep_key: DepKey) -> Optional[Any]:
    """Return scoped instance."""
    current_scope = current_var.get()
    if current_scope is None:
        return None
    return current_scope.get(dep_key)


def _set_scoped_instance(
    current_var: contextvars.ContextVar,
    dep_key: DepKey,
    instance: Any,
    error_message: str,
) -> None:
    """Internal helper for set scoped instance."""
    current_scope = current_var.get()
    if current_scope is None:
        raise InvalidScopeError(error_message)
    current_var.set(current_scope.set(dep_key, instance))


def _dispose_instance(instance: Any) -> None:
    """Internal helper for dispose instance."""
    close = getattr(instance, 'close', None)
    exit_ = getattr(instance, '__exit__', None)
    if callable(exit_):
        try:
            exit_(None, None, None)
        except _SCOPE_CLEANUP_EXCEPTIONS as exc:
            raise ContractError(f'Scope cleanup failed: {exc}') from exc
        return
    if callable(close):
        try:
            close()
        except _SCOPE_CLEANUP_EXCEPTIONS as exc:
            raise ContractError(f'Scope cleanup failed: {exc}') from exc


# ============================================================================
# Module State
# ============================================================================

_current_request_scope: contextvars.ContextVar[Optional[ScopeContext]] = contextvars.ContextVar(
    '_request_scope', default=None
)
_current_session_scope: contextvars.ContextVar[Optional[ScopeContext]] = contextvars.ContextVar(
    '_session_scope', default=None
)
