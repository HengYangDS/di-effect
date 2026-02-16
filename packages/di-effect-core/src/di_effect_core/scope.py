"""Scope management (ADR-005)."""

# ============================================================================
# Imports
# ============================================================================

import contextvars
import time
from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional
from typing import TypeVar

from pyrsistent import pmap
from pyrsistent.typing import PMap

from di_effect_compat import attrs
from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import map_backend
from di_effect_core.exceptions import ContractError
from di_effect_core.exceptions import InvalidScopeError
from di_effect_core.keys import DepKey
from di_effect_core.keys import NameKey
from di_effect_core.keys import ensure_dep_key
from di_effect_core.keys import key_id
from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.pmap_utils import to_pmap
from di_effect_core.registry import Registration
from di_effect_core.registry import Scope

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ContextBuilder',
    'context_builder',
    'ScopeContext',
    'ScopeManager',
    'current_scope_name',
]

# ============================================================================
# Types and Constants
# ============================================================================

C = TypeVar('C')

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ScopeContext:
    """Scope context with copy-on-write instances."""

    _instances: MapBackend = attrs.field(factory=map_backend, alias='_instances')
    _parent: Optional['ScopeContext'] = attrs.field(default=None, alias='_parent')

    def get(self, dep_key: DepKey) -> Optional[Any]:
        key = ensure_dep_key(dep_key)
        if key in self._instances:
            return self._instances[key]
        if self._parent is not None:
            return self._parent.get(key)
        return None

    def set(self, dep_key: DepKey, instance: Any) -> 'ScopeContext':
        key = ensure_dep_key(dep_key)
        return attrs.evolve(self, _instances=self._instances.set(key, instance))


class ScopeManager:
    """Scope manager with version tracking and caches."""

    def __init__(self, version_id: int, lock: Optional[Any] = None) -> None:
        self._version_id = version_id
        self._singletons: MapBackend = map_backend()
        self._lock = lock

    def assert_version(self, version_id: int) -> None:
        if version_id != self._version_id:
            raise ContractError('Scope version mismatch')

    def update_version(self, version_id: int) -> None:
        if version_id == self._version_id:
            return
        if self.current() is not None or self.current_session() is not None:
            raise ContractError('Cannot update scope version with active scope')
        self._version_id = version_id
        self._singletons = map_backend()

    @staticmethod
    def current() -> Optional[ScopeContext]:
        return _current_request_scope.get()

    @staticmethod
    def current_session() -> Optional[ScopeContext]:
        return _current_session_scope.get()

    @staticmethod
    @contextmanager
    def enter_scope(**bindings: Any):
        with _enter_scope_context(_current_request_scope, **bindings) as scope_context:
            yield scope_context

    @staticmethod
    @contextmanager
    def enter_session(**bindings: Any):
        with _enter_scope_context(_current_session_scope, **bindings) as scope_context:
            yield scope_context

    @staticmethod
    @contextmanager
    def enter_session_scope(**bindings: Any):
        with ScopeManager.enter_session(**bindings) as scope_context:
            yield scope_context

    @staticmethod
    @contextmanager
    def enter_tenant_scope(**bindings: Any):
        with ScopeManager.enter_session(**bindings) as scope_context:
            yield scope_context

    @staticmethod
    def clear_session() -> None:
        current = _current_session_scope.get()
        if current is not None:
            ScopeManager._dispose_instances(current)
            _current_session_scope.set(ScopeContext())

    @staticmethod
    def get_request_instance(dep_key: DepKey) -> Optional[Any]:
        return _get_scoped_instance(_current_request_scope, dep_key)

    @staticmethod
    def set_request_instance(dep_key: DepKey, instance: Any) -> None:
        _set_scoped_instance(
            _current_request_scope,
            dep_key,
            instance,
            'No active request scope. Use ScopeManager.enter_scope().',
        )

    @staticmethod
    def get_session_instance(dep_key: DepKey) -> Optional[Any]:
        return _get_scoped_instance(_current_session_scope, dep_key)

    @staticmethod
    def set_session_instance(dep_key: DepKey, instance: Any) -> None:
        _set_scoped_instance(
            _current_session_scope,
            dep_key,
            instance,
            'No active session scope. Use ScopeManager.enter_session().',
        )

    def _get_or_create_singleton(self, key: DepKey, create_instance) -> Any:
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
        return self._singletons.items()

    @staticmethod
    def _dispose_instances(scope_context: ScopeContext) -> None:
        items = sorted(scope_context._instances.items(), key=lambda item: key_id(item[0]))
        for _, instance in items:
            _dispose_instance(instance)

    async def get_instance_async(self, dep_key: DepKey, reg: Registration, create_instance) -> Any:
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


def context_builder(
    key: str,
    bindings: Optional[Mapping[str, object]] = None,
) -> 'ContextBuilder':
    """Create a ContextBuilder with optional bindings."""
    return ContextBuilder(key=key, bindings=bindings or {})


def current_scope_name() -> str:
    if ScopeManager.current() is not None:
        return 'request'
    if ScopeManager.current_session() is not None:
        return 'session'
    return 'global'


@attrs.frozen
class ContextBuilder:
    """Build and bind context objects into request scope."""

    key: str
    bindings: PMap[str, object] = attrs.field(factory=pmap, converter=to_pmap)

    def __attrs_post_init__(self) -> None:
        normalized = normalize_non_empty_str(self.key, field='key')
        object.__setattr__(self, 'key', normalized)

    @contextmanager
    def scope(self, context: Optional[C] = None) -> Iterator[Optional[C]]:
        merged = dict(self.bindings)
        if context is not None:
            merged[self.key] = context
        with ScopeManager.enter_scope(**merged):
            yield context

    def get(self) -> Optional[C]:
        return ScopeManager.get_request_instance(NameKey(self.key))

    def wrap(
        self,
        handler: Callable[..., Any],
        *,
        context_factory: Optional[Callable[..., Optional[C]]] = None,
    ) -> Callable[..., Any]:
        def _wrapped(*args: Any, **kwargs: Any) -> Any:
            context = context_factory(*args, **kwargs) if context_factory else None
            with self.scope(context):
                return handler(*args, **kwargs)

        return _wrapped

    def wrap_async(
        self,
        handler: Callable[..., Any],
        *,
        context_factory: Optional[Callable[..., Optional[C]]] = None,
    ) -> Callable[..., Any]:
        async def _wrapped(*args: Any, **kwargs: Any) -> Any:
            context = context_factory(*args, **kwargs) if context_factory else None
            with self.scope(context):
                return await handler(*args, **kwargs)

        return _wrapped


# ============================================================================
# Private Helpers
# ============================================================================


def _build_scope_stats(
    scope_context: ScopeContext,
    *,
    start_time: float,
    bindings: Mapping[str, Any],
) -> dict:
    return {
        'duration_ms': (time.perf_counter() - start_time) * 1000,
        'bindings_count': len(bindings),
        'instances_created': len(scope_context._instances),  # pylint: disable=protected-access
    }


@contextmanager
def _enter_scope_context(current_var: contextvars.ContextVar, **bindings: Any):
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
    current_scope = current_var.get()
    if current_scope is None:
        raise InvalidScopeError(error_message)
    current_var.set(current_scope.set(dep_key, instance))


def _dispose_instance(instance: Any) -> None:
    close = getattr(instance, 'close', None)
    exit_ = getattr(instance, '__exit__', None)
    if callable(exit_):
        try:
            exit_(None, None, None)
        except (AttributeError, RuntimeError, TypeError, ValueError) as exc:
            raise ContractError(f'Scope cleanup failed: {exc}') from exc
        return
    if callable(close):
        try:
            close()
        except (AttributeError, RuntimeError, TypeError, ValueError) as exc:
            raise ContractError(f'Scope cleanup failed: {exc}') from exc


# ============================================================================
# Module State
# ============================================================================

_current_request_scope: contextvars.ContextVar[Optional['ScopeContext']] = contextvars.ContextVar(
    '_request_scope', default=None
)
_current_session_scope: contextvars.ContextVar[Optional['ScopeContext']] = contextvars.ContextVar(
    '_session_scope', default=None
)
