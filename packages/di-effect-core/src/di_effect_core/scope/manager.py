"""Scope manager and lifecycle helpers.

Responsibility: Manage scope lifetimes and instance caches so reuse stays efficient.
Usage: Use ScopeManager to enter/exit scopes and fetch instances.
Boundary: No injector resolution logic.
"""

# ============================================================================
# Imports
# ============================================================================

import contextvars
import logging
from contextlib import contextmanager
from typing import Any
from typing import Optional

from di_effect_compat import attrs
from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import MapBackendFactory
from di_effect_compat.map_backend import map_backend
from di_effect_core.constants import MAX_SINGLETON_CACHE_SIZE
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.exceptions.scope import InvalidScopeError
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.scope.context import SCOPE_MISSING
from di_effect_core.scope.context import ScopeContext

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SessionToken',
    'ScopeManager',
    'current_scope_name',
]

# ============================================================================
# Types and Constants
# ============================================================================

# Scope cleanup boundary: narrower than DEFAULT_SAFE_EXCEPTIONS to avoid
# swallowing OSError/ArithmeticError during resource disposal.
_SCOPE_CLEANUP_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)
_DISPOSE_CATCH_EXCEPTIONS = (ContractError, *_SCOPE_CLEANUP_EXCEPTIONS)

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
    via ``contextvars``.  Instance methods manage per-injector caches
    (singletons, version tracking, locking) that are bound to a specific
    ``Injector`` lifetime.
    """

    def __init__(
        self,
        version_id: int,
        lock: Optional[Any] = None,
        *,
        max_singletons: Optional[int] = MAX_SINGLETON_CACHE_SIZE,
        map_backend_factory: Optional[MapBackendFactory] = None,
    ) -> None:
        self._version_id = version_id
        self._map_backend_factory = map_backend_factory or map_backend
        self._singletons: MapBackend = self._map_backend_factory()
        self._lock = lock
        self._max_singletons = max_singletons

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
        self._singletons = self._map_backend_factory()

    @staticmethod
    def current() -> Optional[ScopeContext]:
        """Return the current request scope context, if any."""
        return _current_request_scope.get()

    @staticmethod
    def current_session() -> Optional[ScopeContext]:
        """Return the current session scope context, if any."""
        state = _current_session_scope.get()
        if state is None:
            return None
        return state.scope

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
    def new_session(**bindings: Any) -> SessionToken:
        """Create a new session token.

        Args:
            **bindings: Dependency bindings to seed the session.
        Returns:
            SessionToken for explicit propagation.
        """
        parent_state = _current_session_scope.get()
        return SessionToken(_build_session_state(parent_state, bindings))

    @staticmethod
    @contextmanager
    def bind_session(token: SessionToken):
        """Bind a session token to the current context.

        Args:
            token: SessionToken to bind.
        Yields:
            ScopeContext for the active session.
        """
        token_state = token._state
        token_var = _current_session_scope.set(token_state)
        try:
            yield token_state.scope
        finally:
            _current_session_scope.reset(token_var)

    @staticmethod
    def close_session(token: SessionToken) -> None:
        """Dispose a session token and its instances."""
        ScopeManager.clear_session(token)

    @staticmethod
    @contextmanager
    def enter_session(**bindings: Any):
        """Enter a session scope context.

        Args:
            **bindings: Dependency bindings to seed the scope.
        Yields:
            ScopeContext for the active scope.
        """
        token = ScopeManager.new_session(**bindings)
        with ScopeManager.bind_session(token) as scope_context:
            try:
                yield scope_context
            finally:
                ScopeManager.close_session(token)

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
    def clear_session(token: Optional[SessionToken] = None) -> None:
        """Clear the session scope and dispose instances.

        Args:
            token: Optional SessionToken to clear. Defaults to current session.
        Notes:
            Resets the session scope to an empty context.
        """
        state = token._state if token is not None else _current_session_scope.get()
        if state is None:
            return
        ScopeManager._dispose_instances(state.scope)
        state.scope = ScopeContext()

    @staticmethod
    def get_request_instance(dep_key: DepKey) -> Optional[Any]:
        """Return a request-scoped instance if present.

        Args:
            dep_key: Dependency key to look up.
        Returns:
            Instance or None when missing.
        """
        result = _get_scoped_instance(_current_request_scope, dep_key)
        return None if result is SCOPE_MISSING else result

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
        result = _get_scoped_instance(_current_session_scope, dep_key)
        return None if result is SCOPE_MISSING else result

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
        """Return or create singleton (None is a valid cached value).

        Raises:
            CacheSizeExceededError: If cache would exceed the configured limit.
        """
        from di_effect_core.exceptions.resource import CacheSizeExceededError

        cached = self._singletons.get(key, SCOPE_MISSING)
        if cached is not SCOPE_MISSING:
            return cached

        def _check_limit() -> None:
            if self._max_singletons is None:
                return
            if len(self._singletons) >= self._max_singletons:
                raise CacheSizeExceededError(
                    cache_size=len(self._singletons) + 1,
                    limit=self._max_singletons,
                )

        if self._lock is not None:
            with self._lock:
                cached = self._singletons.get(key, SCOPE_MISSING)
                if cached is not SCOPE_MISSING:
                    return cached
                _check_limit()
                instance = create_instance()
                self._singletons = self._singletons.set(key, instance)
                return instance
        _check_limit()
        instance = create_instance()
        self._singletons = self._singletons.set(key, instance)
        return instance

    def _get_or_create_scoped(
        self,
        key: DepKey,
        create_instance,
        getter,
        setter,
        current_var: contextvars.ContextVar,
        error_message: str,
    ) -> Any:
        """Return or create scoped (None is a valid cached value)."""
        instance = getter(key)
        if instance is not SCOPE_MISSING:
            return instance
        _require_scope(current_var, error_message)
        if self._lock is not None:
            with self._lock:
                instance = getter(key)
                if instance is not SCOPE_MISSING:
                    return instance
                _require_scope(current_var, error_message)
                created = create_instance()
                setter(key, created)
                return created
        created = create_instance()
        setter(key, created)
        return created

    async def _get_or_create_singleton_async(self, key: DepKey, create_instance) -> Any:
        """Return or create singleton async (None is a valid cached value).

        Raises:
            CacheSizeExceededError: If cache would exceed the configured limit.
        """
        from di_effect_core.exceptions.resource import CacheSizeExceededError

        cached = self._singletons.get(key, SCOPE_MISSING)
        if cached is not SCOPE_MISSING:
            return cached

        def _check_limit() -> None:
            if self._max_singletons is None:
                return
            if len(self._singletons) >= self._max_singletons:
                raise CacheSizeExceededError(
                    cache_size=len(self._singletons) + 1,
                    limit=self._max_singletons,
                )

        if self._lock is not None:
            async with self._lock:
                cached = self._singletons.get(key, SCOPE_MISSING)
                if cached is not SCOPE_MISSING:
                    return cached
                _check_limit()
                instance = await create_instance()
                self._singletons = self._singletons.set(key, instance)
                return instance
        _check_limit()
        instance = await create_instance()
        self._singletons = self._singletons.set(key, instance)
        return instance

    async def _get_or_create_scoped_async(
        self,
        key: DepKey,
        create_instance,
        getter,
        setter,
        current_var: contextvars.ContextVar,
        error_message: str,
    ) -> Any:
        """Return or create scoped async (None is a valid cached value)."""
        instance = getter(key)
        if instance is not SCOPE_MISSING:
            return instance
        _require_scope(current_var, error_message)
        if self._lock is not None:
            async with self._lock:
                instance = getter(key)
                if instance is not SCOPE_MISSING:
                    return instance
                _require_scope(current_var, error_message)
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

    def iter_singletons(self):
        """Return an iterator over singleton instances."""
        return self._singletons.items()

    @staticmethod
    def _dispose_instances(scope_context: ScopeContext) -> None:
        """Dispose all scoped instances (best-effort).

        Continues disposing remaining instances when one fails, then raises
        a ContractError summarising all failures.
        """
        items = sorted(scope_context._instances.items(), key=lambda item: key_id(item[0]))
        errors = []
        for dep_key, instance in items:
            try:
                _dispose_instance(instance)
            except _DISPOSE_CATCH_EXCEPTIONS as exc:
                errors.append((dep_key, exc))
        if errors:
            summary = '; '.join(f'{key_id(k)}: {e}' for k, e in errors)
            raise ContractError(f'Scope cleanup failed for {len(errors)} instance(s): {summary}')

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
                _raw_request_getter,
                self.set_request_instance,
                _current_request_scope,
                'No active request scope. Use ScopeManager.enter_scope().',
            )

        if reg.scope == Scope.SESSION:
            return await self._get_or_create_scoped_async(
                key,
                create_instance,
                _raw_session_getter,
                self.set_session_instance,
                _current_session_scope,
                'No active session scope. Use ScopeManager.enter_session().',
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


@attrs.mutable
class _SessionState:
    """Mutable session state shared across bound contexts."""

    scope: ScopeContext


def _build_session_state(
    parent_state: Optional[_SessionState],
    bindings: Any,
) -> _SessionState:
    """Build a new session state with optional parent scope."""
    parent_scope = parent_state.scope if parent_state is not None else None
    scope_context = ScopeContext(_parent=parent_scope)

    for key, value in bindings.items():
        scope_context = scope_context.set(NameKey(key), value)

    return _SessionState(scope=scope_context)


@contextmanager
def _enter_scope_context(current_var: contextvars.ContextVar, **bindings: Any):
    """Return enter scope context."""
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


def _get_scoped_instance(current_var: contextvars.ContextVar, dep_key: DepKey) -> Any:
    """Return scoped instance or SCOPE_MISSING when not found."""
    current_scope = current_var.get()
    if current_scope is None:
        return SCOPE_MISSING
    if current_var is _current_session_scope:
        return current_scope.scope._get_raw(dep_key)  # pylint: disable=protected-access
    return current_scope._get_raw(dep_key)  # pylint: disable=protected-access


def _raw_request_getter(dep_key: DepKey) -> Any:
    """Internal getter returning SCOPE_MISSING (not None) for cache checks."""
    return _get_scoped_instance(_current_request_scope, dep_key)


def _raw_session_getter(dep_key: DepKey) -> Any:
    """Internal getter returning SCOPE_MISSING (not None) for cache checks."""
    return _get_scoped_instance(_current_session_scope, dep_key)


def _set_scoped_instance(
    current_var: contextvars.ContextVar,
    dep_key: DepKey,
    instance: Any,
    error_message: str,
) -> None:
    """Return set scoped instance."""
    current_scope = current_var.get()
    if current_scope is None:
        raise InvalidScopeError(error_message)
    if current_var is _current_session_scope:
        current_scope.scope = current_scope.scope.set(dep_key, instance)
        return
    current_var.set(current_scope.set(dep_key, instance))


def _require_scope(current_var: contextvars.ContextVar, error_message: str) -> None:
    """Require active scope before creating instances."""
    if current_var.get() is None:
        raise InvalidScopeError(error_message)


def _dispose_instance(instance: Any) -> None:
    """Dispose a scoped instance.

    Priority: __exit__ > close.  When __exit__ is present it is called with
    ``(None, None, None)`` (normal exit) and ``close`` is skipped.

    Raises:
        ContractError: When cleanup fails (caller decides whether to continue).
    """
    exit_ = getattr(instance, '__exit__', None)
    if callable(exit_):
        try:
            exit_(None, None, None)
        except _SCOPE_CLEANUP_EXCEPTIONS as exc:
            _logger.debug(
                'Scope cleanup __exit__ failed for %s', type(instance).__name__, exc_info=True
            )
            raise ContractError(f'Scope cleanup failed: {exc}') from exc
        return
    close = getattr(instance, 'close', None)
    if callable(close):
        try:
            close()
        except _SCOPE_CLEANUP_EXCEPTIONS as exc:
            _logger.debug(
                'Scope cleanup close() failed for %s', type(instance).__name__, exc_info=True
            )
            raise ContractError(f'Scope cleanup failed: {exc}') from exc


# ============================================================================
# Module State
# ============================================================================

_logger = logging.getLogger(__name__)
_current_request_scope: contextvars.ContextVar[Optional[ScopeContext]] = contextvars.ContextVar(
    '_request_scope', default=None
)
_current_session_scope: contextvars.ContextVar[Optional[_SessionState]] = contextvars.ContextVar(
    '_session_scope', default=None
)
