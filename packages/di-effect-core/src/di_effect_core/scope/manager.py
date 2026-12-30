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
import sys
from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Generator
from collections.abc import Iterable
from contextlib import AbstractAsyncContextManager
from contextlib import AbstractContextManager
from contextlib import contextmanager
from contextlib import nullcontext
from typing import cast

import attrs

import di_effect_core.scope.async_ops as scope_async_ops
import di_effect_core.scope.runtime.active as scope_active
import di_effect_core.scope.runtime.instances as scope_instances
import di_effect_core.scope.runtime.session as scope_session
import di_effect_core.scope.sync_ops as scope_sync_ops
from di_effect_core.constants import MAX_SINGLETON_CACHE_SIZE
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.scope import InvalidScopeError
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.registry.core import Registry
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.registry.versions import RegistryVersion
from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import MapBackendFactory
from di_effect_core.runtime.maps.backend import map_backend
from di_effect_core.scope.context import _SCOPE_MISSING
from di_effect_core.scope.context import ScopeContext
from di_effect_core.scope.runtime.teardown import DeclaredTeardown
from di_effect_core.scope.runtime.teardown import ScopeTeardown
from di_effect_core.scope.runtime.teardown import close_all

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class SessionToken:
    """Session token for explicit session propagation across threads."""

    _binding: scope_session.SessionScopeBinding = attrs.field(alias="_binding")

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
        lock: object | None = None,
        *,
        max_singletons: int | None = MAX_SINGLETON_CACHE_SIZE,
        map_backend_factory: MapBackendFactory | None = None,
        registry: Registry | None = None,
    ) -> None:
        """Initialize the scope manager."""
        self._version_id = version_id
        self._registry = registry
        self._registry_version = None if registry is None else registry.snapshot(version_id)
        self._released = False
        self._map_backend_factory = map_backend_factory or map_backend
        self._singletons: MapBackend = self._map_backend_factory(None)
        self._singleton_teardown = ScopeTeardown()
        self._retired_teardowns: list[ScopeTeardown] = []
        self._transitions = 0
        self._singleton_waiters: dict[object, asyncio.Future] = {}
        self._scoped_waiters: dict[object, asyncio.Future] = {}
        self._lock = lock
        self._lifecycle_lock = (
            cast("AbstractContextManager[object]", lock)
            if hasattr(lock, "__enter__")
            else nullcontext()
        )
        self._active_resolutions = 0
        self._max_singletons = max_singletons

    def assert_version(self, version_id: int) -> None:
        """Assert that the scope version matches."""
        if self._released:
            raise ContractError("Scope has been released; reset before resolution")
        if version_id != self._version_id:
            raise ContractError("Scope version mismatch")

    @property
    def registry_version(self) -> RegistryVersion | None:
        """Return this scope's stable registry binding, refusing released custody."""
        self.assert_version(self._version_id)
        return self._registry_version

    def update_version(self, version_id: int) -> None:
        """Update the scope version and reset singletons."""
        if version_id == self._version_id and not self._released:
            return
        with self.version_transition():
            snapshot = None if self._registry is None else self._registry.snapshot(version_id)
            self._clear_instances()
            self._version_id = version_id
            self._registry_version = snapshot
            self._released = False

    def release(self) -> None:
        """Explicitly relinquish instances and the owned registry-version reference."""
        with self.version_transition():
            self._clear_instances()
            self._registry_version = None
            self._released = True

    @contextmanager
    def version_transition(self) -> Generator[None]:
        """Admit lifecycle effects only while this scope has no active consumers.

        The singleton teardowns that a transition retires run when the outermost transition ends,
        after its caller has brought the injector's state to the new version.
        """
        self._ensure_inactive()
        retired: list[ScopeTeardown] = []
        try:
            with self._lifecycle_lock:
                self._ensure_inactive()
                self._transitions += 1
                try:
                    yield
                finally:
                    self._transitions -= 1
                    if not self._transitions:
                        retired, self._retired_teardowns = self._retired_teardowns, []
        finally:
            # The body's exception, if it raised, is on its way out here and ends the chain.
            close_all(retired[::-1], sys.exception())

    @contextmanager
    def active_version(self, context: AbstractContextManager[object]) -> Generator[object]:
        """Bind a fresh context and keep version custody through its native cleanup."""
        with self._lifecycle_lock:
            self.assert_version(self._version_id)
            self._active_resolutions += 1
        try:
            with context as entered:
                with self._lifecycle_lock:
                    bound_context = entered
                    if isinstance(entered, ScopeContext) and self._registry_version is not None:
                        bound = entered.bind_version(self._registry_version)
                        if self.current() is entered:
                            request_binding = scope_active.REQUEST_SCOPE_CONTEXT_VAR.get()
                            if request_binding is not None:
                                request_binding.scope = bound
                        session = scope_active.SESSION_SCOPE_BINDING_VAR.get()
                        if session is not None and session.scope is entered:
                            session.scope = bound
                        bound_context = bound
                    self._bind_context_version()
                yield bound_context
        finally:
            with self._lifecycle_lock:
                self._active_resolutions -= 1

    def _ensure_inactive(self) -> None:
        """Protect active request/session consumers from version lifecycle effects."""
        if (
            self._active_resolutions
            or self.current() is not None
            or self.current_session() is not None
        ):
            raise ContractError("Cannot update scope version with active scope")

    def _clear_instances(self) -> None:
        """Reset version-owned caches; the singletons' teardown runs when the transition ends."""
        self._retired_teardowns.append(self._singleton_teardown)
        self._singletons = self._map_backend_factory(None)
        self._singleton_teardown = ScopeTeardown()
        self._singleton_waiters = {}
        self._scoped_waiters = {}

    # Scope Context
    @staticmethod
    def current() -> ScopeContext | None:
        """Return the current request scope context, if any."""
        binding = scope_active.REQUEST_SCOPE_CONTEXT_VAR.get()
        if binding is None:
            return None
        return binding.scope

    @staticmethod
    def current_session() -> ScopeContext | None:
        """Return the current session scope context, if any."""
        binding = scope_active.SESSION_SCOPE_BINDING_VAR.get()
        if binding is None:
            return None
        return binding.scope

    @staticmethod
    @contextmanager
    def enter_scope(**bindings: object) -> Generator[ScopeContext]:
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
    def bind_session(token: SessionToken) -> Generator[ScopeContext]:
        """Bind a session token to the current context."""
        with scope_active.bind_session_scope_binding(token._binding) as scope_context:
            yield scope_context

    @staticmethod
    def close_session(token: SessionToken) -> None:
        """Dispose a session token and its instances."""
        ScopeManager.clear_session(token)

    @staticmethod
    @contextmanager
    def enter_session(**bindings: object) -> Generator[ScopeContext]:
        """Enter a session scope context."""
        token = ScopeManager.new_session(**bindings)
        with ScopeManager.bind_session(token) as scope_context:
            try:
                yield scope_context
            finally:
                ScopeManager.close_session(token)

    @staticmethod
    def clear_session(token: SessionToken | None = None) -> None:
        """Reset the session scope to an empty context, then run the teardowns it entered."""
        binding = (
            token._binding if token is not None else scope_active.SESSION_SCOPE_BINDING_VAR.get()
        )
        if binding is None:
            return
        teardown = binding.scope.teardown
        binding.scope = ScopeContext()
        binding.scope_id = object()
        teardown.close()

    # Instance Access
    @staticmethod
    def get_request_instance(dep_key: DepKey) -> object | None:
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
            "No active request scope. Use ScopeManager.enter_scope().",
        )

    @staticmethod
    def get_session_instance(dep_key: DepKey) -> object | None:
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
            "No active session scope. Use ScopeManager.enter_session().",
        )

    def get_instance(
        self,
        dep_key: DepKey,
        reg: Registration,
        create_instance: Callable[[], object],
    ) -> object:
        """Resolve an instance while holding the bound version's active custody."""
        key = ensure_dep_key(dep_key)
        cached = self._cached_instance(key, reg)
        if cached is not _SCOPE_MISSING:
            return cached
        with self._resolution(key, reg):
            if reg.scope == Scope.TRANSIENT:
                return create_instance()

            create_instance = self._entering(reg.scope, create_instance)
            if reg.scope == Scope.SINGLETON:
                return self._get_or_create_singleton(key, create_instance)

            if reg.scope == Scope.REQUEST:
                return self._get_or_create_scoped(
                    key,
                    create_instance,
                    scope_instances.get_raw_request_instance,
                    self.set_request_instance,
                    scope_active.REQUEST_SCOPE_CONTEXT_VAR,
                    "No active request scope. Use ScopeManager.enter_scope().",
                )

            if reg.scope == Scope.SESSION:
                return self._get_or_create_scoped(
                    key,
                    create_instance,
                    scope_instances.get_raw_session_instance,
                    self.set_session_instance,
                    scope_active.SESSION_SCOPE_BINDING_VAR,
                    "No active session scope. Use ScopeManager.enter_session().",
                )

            raise InvalidScopeError(f"Unknown scope: {reg.scope}")

    async def get_instance_async(
        self,
        dep_key: DepKey,
        reg: Registration,
        create_instance: Callable[[], Awaitable[object]],
    ) -> object:
        """Resolve asynchronously without releasing version custody across awaits."""
        key = ensure_dep_key(dep_key)
        cached = self._cached_instance(key, reg)
        if cached is not _SCOPE_MISSING:
            return cached
        with self._resolution(key, reg):
            if reg.scope == Scope.TRANSIENT:
                return await create_instance()

            create_instance = self._entering_async(reg.scope, create_instance)
            if reg.scope == Scope.SINGLETON:
                return await self._get_or_create_singleton_async(key, create_instance)

            if reg.scope == Scope.REQUEST:
                return await self._get_or_create_scoped_async(
                    key,
                    create_instance,
                    scope_instances.get_raw_request_instance,
                    self.set_request_instance,
                    scope_active.REQUEST_SCOPE_CONTEXT_VAR,
                    "No active request scope. Use ScopeManager.enter_scope().",
                    scope_active.current_request_scope_id,
                )

            if reg.scope == Scope.SESSION:
                return await self._get_or_create_scoped_async(
                    key,
                    create_instance,
                    scope_instances.get_raw_session_instance,
                    self.set_session_instance,
                    scope_active.SESSION_SCOPE_BINDING_VAR,
                    "No active session scope. Use ScopeManager.enter_session().",
                    scope_active.current_session_scope_id,
                )

            raise InvalidScopeError(f"Unknown scope: {reg.scope}")

    def iter_singletons(self) -> Iterable[tuple[DepKey, object]]:
        """Return an iterator over singleton instances."""
        return self._singletons.items()

    # Internal Helpers
    def _teardown(self, lifetime: Scope) -> ScopeTeardown:
        """Return the teardown of the scope that owns an instance of this lifetime."""
        if lifetime == Scope.SINGLETON:
            return self._singleton_teardown
        if lifetime == Scope.REQUEST:
            binding = scope_active.REQUEST_SCOPE_CONTEXT_VAR.get()
            context = None if binding is None else binding.scope
        else:
            binding = scope_active.SESSION_SCOPE_BINDING_VAR.get()
            context = None if binding is None else binding.scope
        if context is None:
            raise InvalidScopeError(f"No active {lifetime.value} scope to own a teardown.")
        return context.teardown

    def _entering(
        self, lifetime: Scope, create_instance: Callable[[], object]
    ) -> Callable[[], object]:
        """Enter a declared teardown in the scope that owns the instance it creates."""

        def create() -> object:
            created = create_instance()
            if isinstance(created, DeclaredTeardown):
                value = self._teardown(lifetime).enter(created)
                created.initialize(value)
                return value
            return created

        return create

    def _entering_async(
        self, lifetime: Scope, create_instance: Callable[[], Awaitable[object]]
    ) -> Callable[[], Awaitable[object]]:
        """Enter a declared teardown off the event loop, in the scope that owns the instance."""

        async def create() -> object:
            created = await create_instance()
            if isinstance(created, DeclaredTeardown):
                teardown = self._teardown(lifetime)
                value = await asyncio.to_thread(teardown.enter, created)
                created.initialize(value)
                return value
            return created

        return create

    def _assert_registration(self, key: DepKey, registration: Registration) -> None:
        """Refuse another version's registration before cache or factory effects."""
        snapshot = self.registry_version
        if snapshot is not None and snapshot.get(key) is not registration:
            raise ContractError("Scope registration version mismatch")
        if registration.scope in (Scope.REQUEST, Scope.SESSION):
            self._bind_context_version(registration.scope)

    def _bind_context_version(self, lifetime: Scope | None = None) -> None:
        """Bind each selected native context to this scope's exact immutable snapshot."""
        snapshot = self._registry_version
        if snapshot is None:
            return
        if lifetime in (None, Scope.REQUEST):
            request_binding = scope_active.REQUEST_SCOPE_CONTEXT_VAR.get()
            if request_binding is not None:
                request_binding.scope = request_binding.scope.bind_version(snapshot)
        if lifetime in (None, Scope.SESSION):
            session = scope_active.SESSION_SCOPE_BINDING_VAR.get()
            if session is not None:
                session.scope = session.scope.bind_version(snapshot)

    def _cached_instance(self, key: DepKey, registration: Registration) -> object:
        """Read one immutable cache without locking or accepting a changed binding."""
        version, snapshot = self._version_id, self._registry_version
        self._assert_registration(key, registration)
        if registration.scope == Scope.SINGLETON:
            cached = self._singletons.get(key, _SCOPE_MISSING)
        elif registration.scope == Scope.REQUEST:
            cached = scope_instances.get_raw_request_instance(key)
        elif registration.scope == Scope.SESSION:
            cached = scope_instances.get_raw_session_instance(key)
        else:
            return _SCOPE_MISSING
        if self._released or version != self._version_id or snapshot is not self._registry_version:
            return _SCOPE_MISSING
        return cached

    @contextmanager
    def _resolution(self, key: DepKey, registration: Registration) -> Generator[None]:
        """Keep version custody until the actual synchronous or asynchronous resolve exits."""
        with self._lifecycle_lock:
            self._assert_registration(key, registration)
            self._active_resolutions += 1
        try:
            yield
        finally:
            with self._lifecycle_lock:
                self._active_resolutions -= 1

    def _get_singletons(self) -> MapBackend:
        return self._singletons

    def _set_singletons(self, singletons: MapBackend) -> None:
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
            lock=cast("AbstractContextManager[object] | None", self._lock),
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
            lock=cast("AbstractContextManager[object] | None", self._lock),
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
            lock=cast("AbstractAsyncContextManager[object] | None", self._lock),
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
            lock=cast("AbstractAsyncContextManager[object] | None", self._lock),
        )


def current_scope_name() -> str:
    """Return the current active scope name.

    Notes:
        Uses thread/context-local state to detect active scopes.
    """
    if ScopeManager.current() is not None:
        return "request"
    if ScopeManager.current_session() is not None:
        return "session"
    return "global"
